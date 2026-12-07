"""ORCH-686 (the round fix-spec-close-packet): the close's packet of the
frames ``spec``, ``ingest`` and ``plan`` carries the tool's own verdict of
the unit's review, and the unit's closure stores the verdict.

Measured on the base a7f1ae20 (2026-12-05), through the real ``vsdd survey
spec`` and ``vsdd checkpoint spec`` on a project of the landed builders: a
specification run whose three stored review passes carry the same two
findings of severity high ended blocked, cap, passes 3, rounds used 3; the
checkpoint opened the decision ``spec``; the closure closed with no
``verdict`` key; and the packet read 'the specification is ready to approve'
and '- the tool has not recomputed this review', no finding and no count. A
converged run's packet read the same words. Two faults made it: the three
frames' close_detail wrote the placeholder as the detail's own ``review``, so
the section never fell to the verdict reader, and that reader reads at the
subject 'spec' where the run's records carry ''.

The second round (fix-spec-close-packet-2) answers the confirmation's four
findings. C1-1: the specification's review is two loops — the specification
loop at the run's subject and the scenario loop at the subject
``scenarios`` — and the close is judged by both (row_stages reads the
``scenarios`` verdict), so the packet reads both through one table,
packet.REVIEW_LOOPS: one head line per loop, each loop's findings masked by
its own walled set, the summary counting the blocking findings of every
loop stopped at its cap. Measured on the mark af769676: a clean
specification pass with the scenario loop blocked (cap) on two walled
findings closed with 'the specification is ready to approve' and '- the
review converged (clean): 1 pass, 1 round used', no count and no walled
key. C1-2: the closure stores no verdict while the close holds. C1-4: the
helper takes no frame of its own, prints no finding that is not a dict, and
the wall line is one constant.

Every case that plays a close runs the real survey and the real checkpoint
in process through the dispatcher with the landed builders, HOME outside
the project, the gated stage's gate standing in passing as the landed close
tests arrange it (tests/unit/test_packet_sections_units.py::_spec_close). No
case starts a session or reaches a network.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import survey_plan_project as spp

FIXTURES = Path(__file__).parent / "fixtures" / "packet_sections"

#: The line the three frames' close wrote as their own review on the base.
PLACEHOLDER = "the tool has not recomputed this review"

#: The two findings of the leg the finding names (ORCH-686).
ITER = "spec:e-iter-001-contradicts"
ITER_TITLE = "E-ITER-001 contradicts itself on the exhausted remainder"
CLAIM = "spec:vp-002-claim-not-fixed"
CLAIM_TITLE = "claim E-INPUT-002-uncredited in VP-002 is not fixed"


def _finding(key: str, title: str, *, severity: str = "high",
             path: str = ".factory/specs/product/prd.md") -> dict:
    """One located finding of the specification loop, severe enough and
    grounded enough to block at the ``spec`` perimeter."""
    return {
        "key": key, "title": title, "severity": severity,
        "category": "code", "scope": "spec", "owner": "product-owner",
        "location": {"path": path, "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1", "repro": "read it", "observed": "wrong",
        "expected": "right",
    }


def _passing(root, subject, run, wait=0, retry=""):
    return {"ok": True, "passed": True, "state": "ok", "error": ""}


def _review(run_id: str, head: str, *, workflow: str, pass_: int,
            findings: list, coverage: list, method: str = "review-specs",
            subject: str = "", name: str = "review-adversary",
            claim_checks: list | None = None) -> dict:
    return {
        "step": {"run": run_id, "name": f"{name}-l1-p{pass_}",
                 "workflow": workflow, "subject": subject, "method": method,
                 "loop": 1, "pass": pass_, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": list(findings),
                 "claim_checks": list(claim_checks or []),
                 "coverage": list(coverage)},
    }


def _spec_world(tmp_path, monkeypatch, passes, *, scenarios=(), before_checkpoint=None,
                claim_checks=None):
    """A real spec survey and checkpoint: the spec gate passing, the
    greenfield toolchain whole and every key it sets already set (no
    planned line, no absent-file hold), the architecture stage done, and
    ``passes`` — ``[(pass, findings)]`` — stored as the specification loop's
    adversary records, each accounting for the gate's live items; then
    ``scenarios`` — ``[(pass, findings)]`` — stored as the scenario loop's
    records, the scenario-reviewer's at the subject ``scenarios`` (spec.js's
    second converge; every finding of that reviewer is walled).
    ``before_checkpoint(root, run_id)`` runs after the records are stored.
    ``claim_checks`` — one list a pass of ``passes``, aligned in order — is
    each pass's ``claim_checks`` (fix-spec-severity-reading: the reviewer's
    sentence of the small rule; ``None`` stores ``[]``, as the base did).
    Answers ``(root, exit code, the checkpoint's answer)``."""
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store

    root = spp.make(tmp_path)
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text((FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8"),
                         encoding="utf-8")
    for name, value in (("commands.test", "pytest"),
                        ("commands.test_report", "junit:build/junit.xml"),
                        ("paths.tests", '["tests/**"]'),
                        ("paths.repo_config", '[".gitignore"]'),
                        ("paths.manifests", '["pyproject.toml"]')):
        code, out, err = spp.vsdd(root, "config", "set", name, value, tmp=tmp_path)
        assert code == 0, (out, err)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", _passing)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="")
    live = gate_spec.items(root, "spec", "") or []
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]
    head = head_sha(root)
    for index, (pass_, findings) in enumerate(passes):
        checks = (claim_checks or [])[index] if claim_checks else []
        steps_store.store_step(
            root, _review(run_id, head, workflow="spec", pass_=pass_,
                          findings=findings, coverage=coverage,
                          claim_checks=checks),
            "vsdd-factory:adversary", head)
    scenario_items = gate_spec.items(root, "spec", "scenarios") or []
    scenario_coverage = [{"item": one, "state": "checked", "note": "shown"}
                         for one in scenario_items if isinstance(one, str)]
    for pass_, findings in scenarios:
        steps_store.store_step(
            root, _review(run_id, head, workflow="spec", pass_=pass_,
                          findings=findings, coverage=scenario_coverage,
                          method="review-scenarios", subject="scenarios",
                          name="review-scenarios"),
            "vsdd-factory:scenario-reviewer", head)
    if before_checkpoint is not None:
        before_checkpoint(root, run_id)
    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    assert out.strip(), (code, err)
    return root, code, json.loads(out)


def _capped(*findings) -> list:
    """Three passes that each carry the same open findings: the loop's cap."""
    return [(pass_, list(findings)) for pass_ in (1, 2, 3)]


def _packet(root, cycle: str = spp.CYCLE, ident: str = "spec") -> str:
    return (root / ".factory" / "cycles" / cycle / "decisions"
            / f"{ident}.md").read_text(encoding="utf-8")


def _review_section(packet: str) -> list[str]:
    """The packet's review section: from the verdict's first line to the
    blank line that ends the section."""
    lines = packet.splitlines()
    starts = [at for at, line in enumerate(lines) if line.startswith("- the review ")]
    assert starts, packet
    section: list[str] = []
    for line in lines[starts[0]:]:
        if not line.strip():
            break
        section.append(line)
    return section


def _closure(root, cycle: str, workflow: str, subject: str = "") -> dict:
    from vsdd.state.cycles import closure_read

    return closure_read(root, cycle, workflow, subject) or {}


# ------------------------------------------------------------- the spec ---


def test_a_capped_spec_names_the_cap_the_count_and_each_finding(tmp_path, monkeypatch):
    """(1) The leg's world: three stored passes end at the cap with two high
    findings open. The packet's summary names the cap and the count; the
    review section holds the verdict's line and both findings with key,
    severity and title, blocking first; the placeholder stands nowhere; the
    closure holds the verdict, blocked, 3 passes, 3 rounds used. RED ON THE
    BASE a7f1ae20: 'ready to approve', the placeholder, no closure verdict."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    lines = packet.splitlines()
    assert lines[2] == ("the specification's review stopped at its cap with "
                        "2 findings open"), packet
    assert "ready to approve" not in packet, packet
    assert PLACEHOLDER not in packet, packet
    section = _review_section(packet)
    head = "- the review blocked (cap): 3 passes, 3 rounds used"
    first = f"- blocking: {ITER} (high): {ITER_TITLE}"
    second = f"- blocking: {CLAIM} (high): {CLAIM_TITLE}"
    for line in (head, first, second):
        assert line in section, (line, packet)
    assert section.index(head) < section.index(first) < section.index(second), packet
    assert lines.index(second) < lines.index("## How to decide"), packet
    closure = _closure(root, spp.CYCLE, "spec")
    assert closure.get("state") == "closed", closure
    verdict = closure.get("verdict")
    assert isinstance(verdict, dict), closure
    assert verdict["outcome"] == "blocked", verdict
    assert verdict["passes"] == 3, verdict
    assert verdict["rounds_used"] == 3, verdict
    assert verdict["perimeter"] == "spec", verdict


def test_a_converged_spec_says_so_in_one_line(tmp_path, monkeypatch):
    """(2) A converged run: 'ready to approve', one review line that says
    converged and no finding line; the closure's verdict converged. RED ON
    THE BASE: the placeholder stood as the review, and no verdict."""
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])])
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    lines = packet.splitlines()
    assert lines[2] == "the specification is ready to approve", packet
    assert PLACEHOLDER not in packet, packet
    section = _review_section(packet)
    assert section[0] == "- the review converged (clean): 1 pass, 1 round used", packet
    assert [line for line in section if line.startswith("- the review ")] == [section[0]], packet
    assert not [line for line in lines
                if line.startswith(("- blocking:", "- deferred:"))], packet
    verdict = _closure(root, spp.CYCLE, "spec").get("verdict")
    assert isinstance(verdict, dict), _closure(root, spp.CYCLE, "spec")
    assert verdict["outcome"] == "converged", verdict
    assert verdict["passes"] == 1 and verdict["rounds_used"] == 1, verdict


def test_a_walled_finding_is_its_walled_key_and_severity(tmp_path, monkeypatch):
    """(3) A finding located under ``.factory/holdout/`` (topics/
    walled-findings.md, the landed walled tests' form) is printed as its
    walled key and severity and the wall's line, and nothing else of it:
    its key, its title and the holdout path stand in clear nowhere in the
    packet, the decision record or the closure."""
    from vsdd.state.decisions import decision_read
    from vsdd.state.verdicts import walled_key

    walled = _finding("spec:holdout-hs-001-clause",
                      "the clause of .factory/holdout/HS-001.md reads two ways",
                      path=".factory/holdout/HS-001.md")
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), walled))
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    section = _review_section(packet)
    masked = (f"- blocking: {walled_key(walled['key'])} (high): "
              "details are inside the holdout wall")
    assert masked in section, packet
    assert f"- blocking: {ITER} (high): {ITER_TITLE}" in section, packet
    assert packet.splitlines()[2].endswith("with 2 findings open"), packet
    record = json.dumps(decision_read(root, f"spec@{spp.CYCLE}") or {})
    closure = json.dumps(_closure(root, spp.CYCLE, "spec"))
    for text in (packet, record, closure):
        for secret in (walled["key"], "HS-001", "reads two ways", ".factory/holdout"):
            assert secret not in text, (secret, text)


def test_a_waived_finding_is_not_printed_as_blocking(tmp_path, monkeypatch):
    """(4) The person waived one of the two findings on ``finding.spec``,
    the decision unit (topics/verdicts.md): the packet's verdict is read
    with those waivers — the waived finding is not printed as blocking and
    the count is the one finding left open."""
    from vsdd.state.decisions import decision_open, settle_decision

    def waive(root, _run_id):
        decision_open(root, cycle=spp.CYCLE, kind="finding", subject="spec",
                      packet="# the specification review's findings")
        settle_decision(root, f"finding.spec@{spp.CYCLE}", "waive",
                        [("key", ITER)], "the person waives it", spp.SESSION_ID)

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)),
        before_checkpoint=waive)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    assert packet.splitlines()[2] == ("the specification's review stopped at "
                                      "its cap with 1 finding open"), packet
    section = _review_section(packet)
    assert f"- blocking: {CLAIM} (high): {CLAIM_TITLE}" in section, packet
    assert not [line for line in section if line.startswith(f"- blocking: {ITER}")], packet


def test_no_counted_review_holds_the_close_as_on_the_base(tmp_path, monkeypatch):
    """(7) A specification with no review record that counts does not
    close: the hold's words are the base's, no decision opens, no packet is
    written, and the closure holds no verdict (the bound: what closes and
    what holds does not move)."""
    root, code, data = _spec_world(tmp_path, monkeypatch, [])
    assert code == 1, data
    assert data["ok"] is False, data
    assert data["status"] == "partial", data
    assert "the review verdict is failed (no_result)" in data["error"], data
    assert data["decisions"] == [], data
    path = root / ".factory" / "cycles" / spp.CYCLE / "decisions" / "spec.md"
    assert not path.exists(), path
    closure = _closure(root, spp.CYCLE, "spec")
    assert closure.get("state") != "closed", closure
    assert "verdict" not in closure, closure


def test_a_held_spec_writes_no_verdict_into_its_open_closure(tmp_path, monkeypatch):
    """fix-spec-close-packet-C1-2: a spec run of two passes with two high
    findings open, not yet at its cap of 3, holds (exit 1, status partial)
    and its closure stays open with no ``verdict``: the closure stores the
    verdict only when the checkpoint closed the unit. A counted pass stands
    here — ``verdicts.summary`` is not None — so the guard, not the absence
    of a verdict, keeps it out. Measured on the mark af769676 with the guard
    removed: the open closure was written verdict {outcome failed, passes 2,
    rounds_used 2}."""
    from vsdd.state import verdicts

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        [(pass_, [_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)])
         for pass_ in (1, 2)])
    assert code == 1, data
    assert data["ok"] is False, data
    assert data["status"] == "partial", data
    assert data["decisions"] == [], data
    closure = _closure(root, spp.CYCLE, "spec")
    assert closure.get("state") != "closed", closure
    assert "verdict" not in closure, closure
    assert verdicts.summary(root, "", workflow="spec") is not None


def test_a_frame_of_no_review_loop_writes_no_verdict(tmp_path):
    """fix-spec-close-packet-C2-2: the guard stands. A stand-in context
    whose frame is the hub's multi — a row of no loop in REVIEW_LOOPS (the
    multi frame has no checkpoint_closure of its own) with ``closed=True``
    — writes no verdict into its closure and no error into its errors.
    Under the break ``FSCP-26`` (the guard dropped) the hook reads
    ``loops[0]`` of none and this test fails."""
    from types import SimpleNamespace

    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.surveys import multi
    from vsdd.state.surveys.packet import review_loops, store_review_verdict

    root = spp.make(tmp_path)
    closure_update(root, spp.CYCLE, "multi", "", lambda record: None)
    ctx = SimpleNamespace(root=root, subject="", cycle=spp.CYCLE, errors=[],
                          closed=True, frame=multi.FRAME)
    assert review_loops(ctx) == []
    store_review_verdict(ctx)
    assert ctx.errors == [], ctx.errors
    closure = closure_read(root, spp.CYCLE, "multi", "") or {}
    assert closure.get("state") == "open", closure
    assert "verdict" not in closure, closure


#: Two findings of the scenario loop, located in the holdout wall and raised
#: by the scenario-reviewer (walled twice over: topics/walled-findings.md).
HIDDEN_ONE = "scenarios:hs-001-two-readings"
HIDDEN_ONE_TITLE = "the clause of .factory/holdout/HS-001.md reads two ways"
HIDDEN_TWO = "scenarios:hs-002-missing-step"
HIDDEN_TWO_TITLE = "HS-002 names a step the product lacks"


def test_a_capped_scenario_loop_names_the_cap_and_masks_its_findings(tmp_path, monkeypatch):
    """fix-spec-close-packet-C1-1: the specification loop converged in one
    clean pass, the scenario loop stopped at its cap with two walled
    findings open. The close is judged by both loops (row_stages reads the
    ``scenarios`` verdict; a blocked cap closes at the spec perimeter), so
    the packet reads both: the summary names the cap and the count, the
    review section holds the specification loop's line, the scenario loop's
    line and each finding as its walled key and severity, and no key, title
    or holdout path of either stands in clear in the packet, the decision
    record or the closure. RED ON THE MARK af769676: 'the specification is
    ready to approve' and the one line '- the review converged (clean): 1
    pass, 1 round used', no count and no walled key."""
    from vsdd.state.decisions import decision_read
    from vsdd.state.verdicts import walled_key

    first = _finding(HIDDEN_ONE, HIDDEN_ONE_TITLE, path=".factory/holdout/HS-001.md")
    second = _finding(HIDDEN_TWO, HIDDEN_TWO_TITLE, path=".factory/holdout/HS-002.md")
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])],
                                   scenarios=_capped(first, second))
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    lines = packet.splitlines()
    assert lines[2] == ("the specification's review stopped at its cap with "
                        "2 findings open"), packet
    assert "ready to approve" not in packet, packet
    section = _review_section(packet)
    assert section[0] == "- the review converged (clean): 1 pass, 1 round used", packet
    head = "- the scenario review blocked (cap): 3 passes, 3 rounds used"
    assert head in section, packet
    masked = [f"- blocking: {walled_key(one['key'])} (high): details are inside the "
              "holdout wall" for one in (first, second)]
    for line in masked:
        assert line in section, (line, packet)
        assert section.index(head) < section.index(line), packet
    assert len(section) == 4, section
    record = json.dumps(decision_read(root, f"spec@{spp.CYCLE}") or {})
    closure = json.dumps(_closure(root, spp.CYCLE, "spec"))
    for text in (packet, record, closure):
        for secret in (HIDDEN_ONE, HIDDEN_TWO, HIDDEN_ONE_TITLE, HIDDEN_TWO_TITLE,
                       "HS-001", "HS-002", ".factory/holdout"):
            assert secret not in text, (secret, text)


def test_both_loops_converged_say_so_each_in_one_line(tmp_path, monkeypatch):
    """fix-spec-close-packet-C1-1, the ordinary converged run: both loops
    converged in one clean pass each. 'ready to approve', and one line for
    each loop, nothing else in the section."""
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])],
                                   scenarios=[(1, [])])
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    assert _review_section(packet) == [
        "- the review converged (clean): 1 pass, 1 round used",
        "- the scenario review converged (clean): 1 pass, 1 round used",
    ], packet


def test_a_scenario_loop_with_no_pass_is_said_and_counts_for_nothing(tmp_path, monkeypatch):
    """fix-spec-close-packet-C1-1: a scenario loop that has no counted pass
    (its records absent; the close rule needs the specification loop alone)
    is said in one line and moves no summary: 'ready to approve'."""
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])])
    assert code == 0, data
    packet = _packet(root)
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    assert _review_section(packet) == [
        "- the review converged (clean): 1 pass, 1 round used",
        "- the scenario review has no pass on record",
    ], packet


def test_the_close_reads_the_loops_the_stages_row_reads(tmp_path, monkeypatch):
    """fix-spec-close-packet-C1-1: the close's verdict reads exactly the
    loops the stages row judges the close by — for ``spec`` the
    specification loop at the records' subject with the decision unit's
    waivers and the ``scenarios`` loop as row_stages reads it; for
    ``ingest`` and ``plan`` their one loop; for the hub's ``multi``, which
    borrows the ingest's close detail and runs no review, none. The two
    readers are tied here so they cannot drift apart until row_stages reads
    packet.REVIEW_LOOPS itself. RED ON THE MARK af769676: the close read
    the specification loop alone, and the multi's at the release
    perimeter."""
    from types import SimpleNamespace

    from vsdd.state import verdicts
    from vsdd.state.surveys import ingest, multi, plan, row_stages, spec
    from vsdd.state.surveys.packet import close_review

    reads: list = []

    def reading(project, subject, *, workflow="story", waivers_from=""):
        reads.append((subject, workflow, waivers_from))
        return {"perimeter": "spec", "subject": subject, "head": "h0",
                "passes": 1, "rounds_used": 1, "outcome": "converged",
                "reason": "clean", "blocking": [], "advisory": [],
                "deferred": [], "dismissed": [], "coverage_missing": []}

    monkeypatch.setattr(verdicts, "verdict", reading)
    monkeypatch.setattr(row_stages, "_intake_covers", lambda _root, _run: [])
    walked: dict = {}
    for module in (spec, ingest, plan, multi):
        ctx = SimpleNamespace(root=tmp_path, subject="", run_id="r-686",
                              frame=module.FRAME, measured={}, errors=[])
        row_stages._stages_row(ctx)
        judged = sorted(set(reads))
        reads.clear()
        _summary, lines = close_review(ctx, "the unit")
        printed = sorted(set(reads))
        reads.clear()
        assert printed == judged, (module.FRAME.workflow, judged, printed)
        assert ctx.errors == [], ctx.errors
        walked[module.FRAME.workflow] = (judged, lines)
    assert walked["spec"][0] == [("", "spec", "spec"), ("scenarios", "spec", "")], walked
    assert walked["ingest"][0] == [("", "ingest", "ingest")], walked
    assert walked["plan"][0] == [("", "plan", "plan")], walked
    assert walked["multi"] == ([], []), walked


def test_a_loop_neither_converged_nor_capped_is_named_in_the_summary(tmp_path, monkeypatch):
    """fix-spec-close-packet-C1-4 (c): the summary of a review one of whose
    loops ended neither converged nor at its cap (a stand-in verdict: the
    scenario loop blocked, spec_gap) names that loop, its outcome, its
    reason and its open count, and its walled finding is masked."""
    from types import SimpleNamespace

    from vsdd.state import verdicts
    from vsdd.state.surveys import spec as spec_frame
    from vsdd.state.surveys.packet import close_review
    from vsdd.state.verdicts import walled_key

    root = spp.make(tmp_path)
    hidden = "scenarios:hs-003-gap"

    def standing(project, subject, *, workflow="story", waivers_from=""):
        base = {"perimeter": "spec", "subject": subject, "head": "h0",
                "advisory": [], "deferred": [], "dismissed": [], "coverage_missing": []}
        if subject == "scenarios":
            return {**base, "passes": 2, "rounds_used": 2, "outcome": "blocked",
                    "reason": "spec_gap",
                    "blocking": [{"key": hidden, "severity": "critical",
                                  "title": "HS-003 cannot be met"}]}
        return {**base, "passes": 1, "rounds_used": 1, "outcome": "converged",
                "reason": "clean", "blocking": []}

    def rebuilt(project, subject, *, workflow="story"):
        return {"walled": [hidden] if subject == "scenarios" else []}

    monkeypatch.setattr(verdicts, "verdict", standing)
    monkeypatch.setattr(verdicts, "rebuilt", rebuilt)
    ctx = SimpleNamespace(root=root, subject="", errors=[], frame=spec_frame.FRAME)
    summary, lines = close_review(ctx, "the specification")
    assert summary == ("the specification's scenario review ended blocked "
                       "(spec_gap) with 1 finding open"), summary
    assert lines == [
        "the review converged (clean): 1 pass, 1 round used",
        "the scenario review blocked (spec_gap): 2 passes, 2 rounds used",
        f"blocking: {walled_key(hidden)} (critical): details are inside the holdout wall",
    ], lines
    assert ctx.errors == [], ctx.errors


def test_the_wall_line_is_the_one_review_show_prints():
    """fix-spec-close-packet-C1-4 (2): the packet's wall line is one
    constant, packet.WALL_LINE; since fix-spec-close-packet-C2-4,
    cmd_review.py::_render_findings reads packet.WALL_LINE, and this test
    holds that review show's walled line is that constant's (the read's
    own guard is ::test_review_show_prints_the_packets_wall_line, break
    FSCP-27)."""
    from vsdd.state.cmd_review import _render_findings
    from vsdd.state.surveys.packet import WALL_LINE

    text = _render_findings("spec", {"blocking": [
        {"key": "walled:0123456789ab", "severity": "high", "walled": True}]}, "")
    assert f"- walled:0123456789ab [high] {WALL_LINE}" in text.splitlines(), text


def test_review_show_prints_the_packets_wall_line(monkeypatch):
    """fix-spec-close-packet-C2-4: ``vsdd review show`` reads the packet's
    one constant for the wall line, no literal of its own — the constant
    moved here moves review show's walled line with it. Under the break
    ``FSCP-27`` (the literal back) the moved constant reaches no printed
    line and this test fails."""
    from vsdd.state import cmd_review
    from vsdd.state.surveys import packet

    monkeypatch.setattr(packet, "WALL_LINE", "the wall line of this test")
    text = cmd_review._render_findings("spec", {"blocking": [
        {"key": "walled:0123456789ab", "severity": "high", "walled": True}]}, "")
    assert "- walled:0123456789ab [high] the wall line of this test" \
        in text.splitlines(), text


def test_forty_open_findings_fit_the_packet(tmp_path, monkeypatch):
    """(8) Forty open findings with long keys and long multi-byte titles:
    the packet is written inside the store's cap of 12,000 bytes, cut by the
    packet's own fit ('(and N more)'), never a fault; the summary counts all
    forty and the choices and the who-settles sentence stand whole."""
    findings = [
        _finding(f"spec:.factory/specs/product/prd.md:clause-{n:02d}-" + "k" * 120,
                 f"{n:02d} " + "é" * 150)
        for n in range(40)
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, _capped(*findings))
    assert code == 0, data
    assert data["ok"] is True, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    assert len(packet.encode("utf-8")) <= 12_000, len(packet.encode("utf-8"))
    lines = packet.splitlines()
    assert lines[2] == ("the specification's review stopped at its cap with "
                        "40 findings open"), packet
    assert "- the review blocked (cap): 3 passes, 3 rounds used" in lines, packet
    assert [line for line in lines if line.startswith("(and ") and line.endswith(" more)")], packet
    assert "vsdd decide spec approve [variant=<value>] [topology=<value>] [flags=<value>] [-- note]" in lines
    assert lines[-1].startswith("A person settles this: type /vsdd-factory:decide spec "), packet


def test_a_title_is_scrubbed_and_cut(tmp_path, monkeypatch):
    """The helper's title is scrubbed of the machine's paths and cut as the
    packet's other lines are (the packet's byte clip, the cut named): a
    title that holds the project's absolute path and runs past the line's
    cap prints root-relative and cut. The verdict stands in (the schema caps
    a stored title at 160 characters; the helper's own guard is measured)."""
    from types import SimpleNamespace

    from vsdd.state import verdicts
    from vsdd.state.surveys import spec as spec_frame
    from vsdd.state.surveys.packet import close_review

    root = spp.make(tmp_path)
    title = f"{root}/.factory/specs/product/prd.md holds " + "a long word " * 200

    def standing(project, subject, *, workflow="story", waivers_from=""):
        if subject == "scenarios":  # the scenario loop: no counted pass
            return {"perimeter": "spec", "subject": subject, "head": "",
                    "passes": 0, "rounds_used": 0, "outcome": "failed",
                    "reason": "no_result", "blocking": [], "advisory": [],
                    "deferred": [], "dismissed": [], "coverage_missing": []}
        return {"perimeter": "spec", "subject": subject, "head": "h0",
                "passes": 3, "rounds_used": 3, "outcome": "blocked",
                "reason": "cap", "blocking": [{"key": "spec:x", "severity": "high",
                                              "title": title}],
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}

    monkeypatch.setattr(verdicts, "verdict", standing)
    ctx = SimpleNamespace(root=root, subject="", errors=[], frame=spec_frame.FRAME)
    summary, lines = close_review(ctx, "the specification")
    assert summary == "the specification's review stopped at its cap with 1 finding open"
    assert lines[0] == "the review blocked (cap): 3 passes, 3 rounds used", lines
    line = lines[1]
    assert line.startswith("blocking: spec:x (high): .factory/specs/product/prd.md holds a long word"), line
    assert str(root) not in line, line
    assert line.endswith(" …"), line
    assert len(line.encode("utf-8")) <= 1_200 + len(" …".encode("utf-8")), len(line)
    assert ctx.errors == [], ctx.errors


def test_a_fault_of_the_read_is_loud_and_the_decision_opens(tmp_path, monkeypatch):
    """A fault of the verdict's read in the close is loud in the answer's
    error, as the digest's is, and the close still opens its decision, the
    packet's review line naming the fault — and no finding's text is
    printed, since the walled set could not be had."""
    from vsdd.state import verdicts
    from vsdd.state.store import StoreCorrupt

    def broken(project, subject, *, workflow="story"):
        raise StoreCorrupt("corrupt", "the step record does not parse")

    def arm(_root, _run_id):
        monkeypatch.setattr(verdicts, "rebuilt", broken)

    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)),
        before_checkpoint=arm)
    assert data["ok"] is False, data
    assert ("the review verdict could not be read: the step record does not "
            "parse") in data["error"], data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root)
    assert packet.splitlines()[2] == ("the specification's review verdict could "
                                      "not be read"), packet
    assert ("- the review verdict could not be read: the step record does not "
            "parse") in packet.splitlines(), packet
    for secret in (ITER, CLAIM, ITER_TITLE, CLAIM_TITLE, PLACEHOLDER):
        assert secret not in packet, (secret, packet)


# ----------------------------------------------------------- the ingest ---


def _ingest_world(tmp_path, passes):
    """A real project ingest closed on needs_human (the arrangement of
    test_packet_sections_units.py::_ingest_closed_packet): the coverage gate
    measured passing, the report's synthesis stored, and ``passes`` stored
    as the review loop's adversary records."""
    from tests.unit import baseline_project
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = baseline_project.make(tmp_path)
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text((FIXTURES / "toolchain-commands.toml").read_text(encoding="utf-8"),
                         encoding="utf-8")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--guidance-uri", "packet",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, f"the real survey failed: {out}\n{err}"
    run_id = json.loads(out)["run_id"]
    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]
    steps_store.store_step(root, {
        "step": {"run": run_id, "workflow": "ingest", "name": "synthesis",
                 "subject": "", "method": "ingest-synthesis", "attempt": 1},
        "status": "done", "summary": "the recovered shape", "head": head,
        "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head)
    for pass_, findings in passes:
        steps_store.store_step(
            root, _review(run_id, head, workflow="ingest", pass_=pass_,
                          findings=findings, coverage=[]),
            "vsdd-factory:adversary", head)
    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert out.strip(), (code, err)
    return root, code, json.loads(out)


def test_a_capped_ingest_names_the_cap_and_the_finding(tmp_path):
    """(5) The project ingest at its cap of 2 with one finding open: the
    summary names the cap and the count for the recovered baseline, the
    review section holds the verdict's line and the finding, the
    placeholder (the old declared line too) stands nowhere, and the
    ingest's closure stores the verdict. RED ON THE BASE."""
    contract = "spec:contract-cap-001"
    title = "the recovered contract names no error path"
    root, code, data = _ingest_world(
        tmp_path, [(pass_, [_finding(contract, title,
                                     path=".factory/specs/architecture/x.md")])
                   for pass_ in (1, 2)])
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root, "_standing")
    assert packet.splitlines()[2] == ("the recovered baseline's review stopped "
                                      "at its cap with 1 finding open"), packet
    assert PLACEHOLDER not in packet, packet
    section = _review_section(packet)
    assert section[0] == "- the review blocked (cap): 2 passes, 2 rounds used", packet
    assert f"- blocking: {contract} (high): {title}" in section, packet
    verdict = _closure(root, "_standing", "ingest").get("verdict")
    assert isinstance(verdict, dict), _closure(root, "_standing", "ingest")
    assert verdict["outcome"] == "blocked" and verdict["passes"] == 2, verdict


def test_a_reference_ingest_opens_no_decision_as_on_the_base(tmp_path):
    """(5) A reference ingest (a subject) runs no review: its close opens
    no decision and its closure holds no verdict, as on the base (the
    arrangement of test_survey_build_frames.py's reference close)."""
    import subprocess

    from vsdd.state import steps as steps_store

    root = spp.make(tmp_path)
    key = spp.caller_key(root, session="ingest-ref-686")
    subprocess.run(["git", "-C", str(root), "worktree", "add", ".reference/libfoo", "HEAD"],
                   check=True, capture_output=True, text=True, timeout=60)
    code, out, err = spp.vsdd(root, "survey", "ingest", "--subject", "libfoo",
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    survey = json.loads(out)
    run_id, head = survey["run_id"], survey.get("head") or ""
    for name in ("port-analysis", "disposition"):
        steps_store.store_step(root, {
            "step": {"run": run_id, "workflow": "ingest", "name": name,
                     "subject": "", "method": name, "attempt": 1},
            "status": "done", "summary": "", "head": head,
            "artifacts": [], "gates": [], "data": {}},
            "vsdd-factory:codebase-analyzer", head)
    code, out, err = spp.vsdd(root, "checkpoint", "ingest", "--run", run_id,
                              "--wait", "60", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["ok"] is True and data["status"] == "done", data
    assert data["decisions"] == [], data
    closure = _closure(root, survey["cycle"], "ingest", "libfoo")
    assert closure.get("state") == "closed", closure
    assert "verdict" not in closure, closure


# ------------------------------------------------------------- the plan ---


def test_a_converged_plan_says_so_in_one_line(tmp_path, monkeypatch):
    """(6) The plan's close after a converged review (two passes, nothing
    open; over the ceiling of agents, so the plan's decision opens): the
    summary stays the plan's, one review line says converged, and the plan's
    closure stores the verdict (the arrangement of
    test_survey_build_frames.py's real plan close). RED ON THE BASE."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-686",
                   subject="", request="")
    head = head_sha(root)
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=[], method="review-stories",
                          coverage=[{"item": story, "state": "checked", "note": "ok"}]),
            "vsdd-factory:adversary", head)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"], "--json")
    assert code == 0, (out, err)
    data = json.loads(out)
    assert [row["id"] for row in data["decisions"]] == ["plan"], data
    packet = _packet(root, cycle, "plan")
    assert packet.splitlines()[2] == "the plan is ready to approve", packet
    assert PLACEHOLDER not in packet, packet
    section = _review_section(packet)
    assert section[0] == "- the review converged (clean): 2 passes, 2 rounds used", packet
    assert [line for line in section if line.startswith("- the review ")] == [section[0]], packet
    verdict = _closure(root, cycle, "plan").get("verdict")
    assert isinstance(verdict, dict), _closure(root, cycle, "plan")
    assert verdict["outcome"] == "converged" and verdict["perimeter"] == "plan", verdict
