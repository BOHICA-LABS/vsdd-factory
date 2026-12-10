"""The round co-final-product-453: the close's packet says what was
advisory (ORCH-722, the packet's half — the head line's advisory count and
highest severity, each advisory finding of severity critical or high named
after the open findings, and the converged summary's clause), and the
release decision's packet names the advisory findings of an earlier pass
that no later pass raised again and no fix story's commit touched at its
location (ORCH-770, the naming half).

Worlds through the real commands: a ``spec`` close and a ``plan`` close over
a pass whose findings carry no anchor (the kept measure's cells c01, c04,
c05 and c12, played on the base 5b9b948b on 2026-12-10: the packet named no
advisory finding and the summary said ``ready to approve`` alone), and a
verify world whose first pass leaves one blocking and two advisory
findings, its fix story written by the real ``vsdd story new-fix``, and a
second pass that does not raise the advisory findings again. The
byte-for-byte bound is pinned by the clean and the medium closes; the
walled advisory's line is its walled key and severity with the wall's
words, the title printed nowhere."""

from __future__ import annotations

import json
import subprocess

from tests.unit import survey_build_project as sbp
from tests.unit import verdicts_rest_fixtures
from tests.unit import survey_plan_project as spp
from tests.unit import test_packet_sections_units as tps
from tests.unit.survey_plan_project import caller_key

CYCLE = spp.CYCLE
#: The survey-build world's own cycle: the verify world is built on
#: sbp.make, whose cycle is ``c-1`` (the plan world's is ``product-1``).
SBP_CYCLE = sbp.CYCLE
STORY = sbp.STORY
WAVE = "w1"


# ----------------------------------------------------------------- the findings


def finding(key, severity, *, spec_ref="", repro="", category="code",
            scope="spec", owner="product-owner", path=".factory/specs/product/prd.md",
            title=None):
    return {
        "key": key, "title": title if title is not None else "The " + key,
        "severity": severity, "category": category, "scope": scope,
        "owner": owner,
        "location": {"path": path, "line_start": 1, "line_end": 2,
                     "quote": "quoted"},
        "spec_ref": spec_ref, "repro": repro,
        "observed": "observed", "expected": "expected",
    }


def _spec_finding(key, severity, **kw):
    one = finding(key, severity, **kw)
    one["location"] = {"path": kw.get("path", ".factory/specs/product/prd.md"),
                       "line_start": 1, "line_end": 2}
    return one


def _plan_finding(key, severity, **kw):
    one = finding(key, severity, scope="spec", owner="story-writer", **kw)
    one["location"] = {"path": ".factory/stories/E-4/S-4.01.md",
                       "line_start": 1, "line_end": 2}
    return one


# ------------------------------------------------------- ORCH-722: the closes


def _spec_world(tmp_path, monkeypatch):
    from vsdd.state import gate_evidence

    whole = (tps.FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
    root = spp.make(tmp_path)
    tps._write_toolchain(root, whole)
    for name, value in (("commands.test", "pytest"),
                        ("commands.test_report", "junit:build/junit.xml"),
                        ("paths.tests", '["tests/**"]'),
                        ("paths.repo_config", '[".gitignore"]'),
                        ("paths.manifests", '["pyproject.toml"]')):
        code, out, err = spp.vsdd(root, "config", "set", name, value,
                                  tmp=tmp_path)
        assert code == 0, (out, err)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec",
                        lambda root, subject, run, wait=0, retry="": {
                            "ok": True, "passed": True, "state": "ok",
                            "error": ""})
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    return root, json.loads(out)["run_id"], key


def _store_pass(root, run_id, workflow, method, findings, coverage, pass_=1):
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "name": f"review-adversary-l1-p{pass_}",
                 "workflow": workflow, "subject": "", "method": method,
                 "loop": 1, "pass": pass_, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": findings,
                 "claim_checks": [], "coverage": coverage}},
        "vsdd-factory:adversary", head)


def _checkpoint(root, run_id, key, workflow, tmp_path):
    from vsdd.state.cycles import closure_read

    code, out, err = spp.vsdd(root, "checkpoint", workflow, "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out) if out.strip() else {}
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / f"{workflow}.md")
    text = packet.read_text(encoding="utf-8") if packet.exists() else ""
    closure = closure_read(root, CYCLE, workflow, "") or {}
    return data, text, closure


def _spec_close(tmp_path, monkeypatch, findings):
    from vsdd.gates import gate_spec

    root, run_id, key = _spec_world(tmp_path, monkeypatch)
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="")
    live = gate_spec.items(root, "spec", "") or []
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]
    _store_pass(root, run_id, "spec", "review-specs", findings, coverage)
    return _checkpoint(root, run_id, key, "spec", tmp_path)


def test_spec_close_names_one_high_advisory(tmp_path, monkeypatch):
    """ORCH-722, cell c01: a spec close over one high finding with no
    anchor — the head line names the advisory count and its highest
    severity, the finding is named after the open findings, and the
    summary says what was taken as advisory."""
    data, packet, closure = _spec_close(
        tmp_path, monkeypatch, [_spec_finding("spec:rule-order", "high")])
    assert data.get("status") == "needs_human"
    assert ("the review converged (clean): 1 pass, 1 round used; "
            "1 advisory, the highest high") in packet
    assert ("advisory: spec:rule-order (high, advisory): "
            "The spec:rule-order") in packet
    summary_line = next(line for line in packet.splitlines()
                        if line.startswith("the specification is ready to "
                                           "approve"))
    assert summary_line == ("the specification is ready to approve; 1 finding "
                            "of severity high was taken as advisory and "
                            "is listed below")


def test_spec_close_clean_prints_as_the_base(tmp_path, monkeypatch):
    """ORCH-722's bound, cell c05: a close with no advisory finding of
    severity critical or high prints what the base printed — no advisory
    clause in the review's head line, no listing, the summary alone."""
    data, packet, _closure = _spec_close(tmp_path, monkeypatch, [])
    assert data.get("status") == "needs_human"
    assert "the review converged (clean): 1 pass, 1 round used" in packet
    assert "; 1 advisory" not in packet and "advisory," not in packet
    assert "the specification is ready to approve" in packet
    assert "were taken as advisory" not in packet
    assert "was taken as advisory" not in packet


def test_spec_close_medium_prints_as_the_base(tmp_path, monkeypatch):
    """ORCH-722's bound, cell c04: a close over one medium advisory prints
    as the base — the medium is listed nowhere and said in no clause."""
    data, packet, _closure = _spec_close(
        tmp_path, monkeypatch, [_spec_finding("spec:rule-order", "medium")])
    assert data.get("status") == "needs_human"
    assert ("the review converged (clean): 1 pass, 1 round used") in packet
    assert "advisory" not in packet.replace("advisory findings", "")
    assert "spec:rule-order" not in packet
    assert "the specification is ready to approve" in packet


def test_spec_close_walled_advisory_hides_the_title(tmp_path, monkeypatch):
    """ORCH-722: a walled advisory finding of severity high is named as its
    walled key and severity with the wall's words — its title and path are
    printed nowhere."""
    hidden = _spec_finding("code:hidden-defect", "high",
                           path=".factory/holdout/scenarios/x.md")
    data, packet, _closure = _spec_close(tmp_path, monkeypatch, [hidden])
    assert data.get("status") == "needs_human"
    assert ("1 advisory, the highest high") in packet
    assert "advisory: walled:" in packet, packet
    assert "details are inside the holdout wall" in packet
    assert "The code:hidden-defect" not in packet
    assert "code:hidden-defect" not in packet
    assert ".factory/holdout" not in packet


def _plan_close(tmp_path, monkeypatch, findings):
    """The plan world with ``stops.plan = always``, the plan's review pass
    stored with ``findings``: the close answers ``(data, packet, closure)``."""
    from vsdd.gates import gate_plan
    from vsdd.state import gate_evidence
    from tests.unit import _repo

    root = spp.make(tmp_path)
    spp.approve_spec(root)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec",
                        lambda root, subject, run, wait=0, retry="": {
                            "ok": True, "passed": True, "state": "ok",
                            "error": ""})
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="": {
                            "ok": True, "passed": True, "state": "ok",
                            "error": "",
                            "metrics": {"estimate": {"stories": 7,
                                                     "waves": 4,
                                                     "agents": 66}}})
    _repo.set_keys(root, "stops", plan="always")
    key = caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "plan", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    spp.step_record(root, run_id, "schedule", workflow="plan", subject="")
    live = gate_plan.items(root, "plan", "") or []
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]
    _store_pass(root, run_id, "plan", "review-stories", findings, coverage)
    return _checkpoint(root, run_id, key, "plan", tmp_path)


def test_plan_close_names_both_high_advisories(tmp_path, monkeypatch):
    """ORCH-722, cell c12 (stops.plan = always): the plan close's summary
    says what was advisory and the review names both high findings."""
    data, packet, _closure = _plan_close(tmp_path, monkeypatch, [
        _plan_finding("traceability:.factory/stories/E-4/S-4.01.md:depends_on",
                      "high"),
        _plan_finding("traceability:.factory/stories/E-2/S-2.01.md:wake", "high"),
    ])
    assert data.get("status") == "needs_human"
    assert ("the review converged (clean): 1 pass, 1 round used; "
            "2 advisory, the highest high") in packet
    assert ("advisory: traceability:.factory/stories/E-4/S-4.01.md:depends_on"
            " (high, advisory): The traceability") in packet
    summary_line = next(line for line in packet.splitlines()
                        if line.startswith("the plan is ready to approve"))
    assert summary_line == ("the plan is ready to approve; 2 findings of "
                            "severity high were taken as advisory and are "
                            "listed below")


def test_plan_close_names_a_domain_finding_in_the_advisory_lines(
        tmp_path, monkeypatch):
    """C1-3: the plan's close prints no domain block, so a severe advisory
    finding left open in a domain file is named among the advisory lines —
    spared there it appeared nowhere in the packet."""
    domain = _plan_finding("traceability:domain-rule", "high")
    domain["location"] = {"path": ".factory/specs/product/domain/rules.md",
                          "line_start": 1, "line_end": 2}
    data, packet, _closure = _plan_close(tmp_path, monkeypatch, [domain])
    assert data.get("status") == "needs_human"
    assert ("1 advisory, the highest high") in packet
    assert ("advisory: traceability:domain-rule (high, advisory): "
            "The traceability:domain-rule") in packet
    assert ("advisory findings left open in the domain files") not in packet


# ------------------------------------------- ORCH-770: the release's packet


def _git(root, *args):
    done = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                          text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _stand_rounds(monkeypatch, run, rounds):
    """The measured rounds of the release perimeter, stood in (N1): the
    keep-out of s4's world, the verdicts-rest stub source."""
    verdicts_rest_fixtures.use_rounds(
        monkeypatch,
        [{"run": run, "round": number, "sha": sha, "passed": True,
          "findings": [], "needs": {"security": False, "ui": False},
          "batches": 0, "holdout": {"seed": "", "contracts": {}}}
         for number, sha in rounds],
        workflow="release")


def _verify_world(tmp_path, monkeypatch):
    """The verify-ready project of the landed frames tests, the release gate
    standing (the world of test_co_final_product_299_round)."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    sbp.deliver(root, CYCLE, STORY)
    sbp.wave_closed(root, WAVE)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": sbp.head_of(root),
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [], "flaky": [],
    })
    return root


def _open_run(root):
    """The verify run of the cycle, opened under the caller's own session
    and holding its lock, as the survey's one call joins them: the
    dispatcher's run gate reads the session the caller key names (O-RUN),
    and the fix story's admission reads the run's lock."""
    from vsdd.state import locks

    begun = locks.run_begin(root, scope=locks.lock_scope(root),
                            workflow="verify", subject="",
                            session=spp.SESSION_ID, cycle=SBP_CYCLE)
    assert begun.get("ok"), begun
    run = begun.get("run")
    return str(run["id"] if isinstance(run, dict) else run)


def _verify_finding(key, severity, path, *, spec_ref="", title=None):
    return finding(key, severity, spec_ref=spec_ref, scope="unit",
                   owner="implementer", path=path, title=title)


def _store_verify_pass(root, run, method, pass_no, findings, checks=None):
    """One verify review pass stored as a run stores it (s4's shape): the
    release perimeter's adversary method is ``review-system``."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run, "name": f"review-adversary-l1-p{pass_no}",
                 "workflow": "verify", "subject": "", "method": "review-system",
                 "loop": 1, "pass": pass_no, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": findings,
                 "claim_checks": list(checks or []),
                 "coverage": [{"item": "AC-1", "state": "checked",
                               "note": ""}]}},
        "vsdd-factory:adversary", head)


def test_release_packet_names_earlier_pass_advisories(tmp_path, monkeypatch):
    """ORCH-770, the leg's shape: pass 1 leaves one blocking and two
    advisory findings; the real ``vsdd story new-fix`` writes the fix story
    for the blocking one; the fix story's commit touches its location; pass
    2 raises a new low and neither medium again; the release decision's
    packet names the two medium findings of pass 1 under ``found in an
    earlier pass and not raised again:``, each with its key, severity, the
    title and the pass, and the fix story's own finding is not listed."""
    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head1 = sbp.head_of(root)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding(
        "code:msg-prefix", "medium", "src/message.py",
        title="Empty-sequence messages do not begin with the prefix")
    medium_two = _verify_finding(
        "code:nan-member", "medium", "src/nan.py",
        title="NaN member raises ValueError instead of propagating")
    walled = _verify_finding("code:hidden", "medium",
                             ".factory/holdout/scenarios/x.md",
                             title="The hidden scenario finding")
    _store_verify_pass(root, run, "review-system", 1,
                       [blocking, medium_one, medium_two, walled])
    _stand_rounds(monkeypatch, run, [(1, head1)])

    code, out, err = sbp.vsdd(root, "story", "new-fix", "--verify",
                              "--round", "1", "--run", run, "--json",
                              key=caller_key(root))
    answer = json.loads(out) if out.strip() else {}
    assert code == 0 and answer.get("ok"), f"refused: {out} {err}"
    units = answer.get("units") or []
    assert [one["fixes"] for one in units] == [["code:no-public-module"]]
    story_id = units[0]["id"]

    # The fix story's commit touches the blocking finding's location: the
    # closing pass verifies the integration head that carries it.
    src = root / "src"
    src.mkdir(exist_ok=True)
    (src / "math.py").write_text("def mean(xs):\n    return sum(xs) / len(xs)\n",
                                 encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "fix: the public module tally.stats stands")
    head2 = sbp.head_of(root)
    from vsdd.state.cycles import closure_update

    def delivered(record: dict) -> None:
        record.setdefault("delivery", {}).update({
            "state": "merged", "base": head1, "head": head2,
            "merged_sha": head2})

    closure_update(root, SBP_CYCLE, "story", story_id, delivered)

    _store_verify_pass(root, run, "review-system", 2,
                       [_verify_finding("code:new-low", "low", "src/low.py")],
                       checks=[{"key": "code:no-public-module",
                                "outcome": "resolved", "note": "delivered"}])
    _stand_rounds(monkeypatch, run, [(1, head1), (2, head2)])
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")


    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    assert code == 0, (out, err)
    if out.strip():
        json.loads(out)  # the close answers a JSON record
    packet = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
              / "release.md")
    assert packet.exists(), f"no packet: {out}"
    text = packet.read_text(encoding="utf-8")
    assert "found in an earlier pass and not raised again:" in text, text
    assert ("pass 1: code:msg-prefix (medium): Empty-sequence messages do "
            "not begin with the prefix") in text
    assert ("pass 1: code:nan-member (medium): NaN member raises ValueError "
            "instead of propagating") in text
    assert "pass 1: code:no-public-module" not in text
    assert "pass 2: code:new-low" not in text
    assert "pass 1: walled:" in text, text
    assert "details are inside the holdout wall" in text
    assert "The hidden scenario finding" not in text
    assert "the cycle is verified at" in text


def test_newfix_serves_blocking_and_no_story_for_advisories_alone(
        tmp_path, monkeypatch):
    """ORCH-770: a round with advisory findings alone writes no fix story —
    the command answers ok, no units (the loop converges, as today) — and
    the round with a blocking finding serves that one."""
    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head = sbp.head_of(root)
    _store_verify_pass(root, run, "review-system", 1, [
        _verify_finding("code:kept-medium", "medium", "src/kept.py"),
        _verify_finding("code:kept-low", "low", "src/kept.py"),
    ])
    _stand_rounds(monkeypatch, run, [(1, head)])
    code, out, err = sbp.vsdd(root, "story", "new-fix", "--verify",
                              "--round", "1", "--run", run, "--json",
                              key=caller_key(root))
    answer = json.loads(out) if out.strip() else {}
    assert code == 0 and answer.get("ok"), f"refused: {out} {err}"
    assert answer.get("units") == []

    _store_verify_pass(root, run, "review-system", 2, [
        _verify_finding("code:blocker", "high", "src/held.py",
                        spec_ref="VP-002"),
        _verify_finding("code:kept-medium", "medium", "src/kept.py"),
    ])
    _stand_rounds(monkeypatch, run, [(1, head), (2, head)])
    code, out, err = sbp.vsdd(root, "story", "new-fix", "--verify",
                              "--round", "2", "--run", run, "--json",
                              key=caller_key(root))
    answer = json.loads(out) if out.strip() else {}
    assert code == 0 and answer.get("ok"), f"refused2: {out} {err}"
    assert [one["fixes"] for one in answer.get("units") or []] == \
        [["code:blocker"]]


# ------------------------- C1-1: the earlier passes read through the verdict


def _release_world(tmp_path, monkeypatch, pass_one, pass_two, checks):
    """The leg's shape with the rounds stood in and both passes stored:
    pass 1 ``pass_one``, pass 2 ``pass_two`` with ``checks``; no fix story
    delivered. Answers ``(root, run, packet text)`` after the close."""
    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head1 = sbp.head_of(root)
    _store_verify_pass(root, run, "review-system", 1, pass_one)
    _stand_rounds(monkeypatch, run, [(1, head1)])
    _store_verify_pass(root, run, "review-system", 2, pass_two,
                       checks=checks)
    head2 = sbp.head_of(root)
    _stand_rounds(monkeypatch, run, [(1, head1), (2, head2)])
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    assert code == 0, (out, err)
    packet = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
              / "release.md")
    return root, run, packet.read_text(encoding="utf-8") if packet.exists() \
        else ""


def test_release_packet_names_fix_commit_off_the_blockers_path(
        tmp_path, monkeypatch):
    """C1-1 (1): only the judged advisory bucket is listed — the packet
    names the two medium findings of pass 1 and never the blocking finding
    its claim check resolved."""
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    medium_two = _verify_finding("code:nan-member", "medium", "src/nan.py",
                                 title="The NaN member raises")
    _root, _run, text = _release_world(
        tmp_path, monkeypatch,
        [blocking, medium_one, medium_two],
        [_verify_finding("code:new-low", "low", "src/low.py")],
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"}])
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix (medium): The prefix wanders" in text
    assert "pass 1: code:nan-member (medium): The NaN member raises" in text
    assert "pass 1: code:no-public-module" not in text, text
    assert "pass 2: code:new-low" not in text, text


def test_release_packet_reads_the_judged_cycles_runs_alone(
        tmp_path, monkeypatch):
    """C1-1 (2): an open hotfix cycle whose verify run holds a pass of its
    own is unread at the product cycle's close — the hotfix finding is
    printed nowhere in the product's release packet."""
    from vsdd.state import locks

    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head1 = sbp.head_of(root)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    _store_verify_pass(root, run, "review-system", 1,
                       [blocking, medium_one])
    _store_verify_pass(root, run, "review-system", 2,
                       [_verify_finding("code:new-low", "low", "src/low.py")],
                       checks=[{"key": "code:no-public-module",
                                "outcome": "resolved", "note": "delivered"}])
    head2 = sbp.head_of(root)
    # The hotfix cycle's own verify run, opened after the product's passes:
    # its record stands beside theirs in the store, its round counted.
    hotfix = sbp.open_hotfix(root)
    begun = locks.run_begin(
        root, scope=locks.lock_scope(root, branch="hotfix-test"),
        workflow="verify", subject="", session=spp.SESSION_ID, cycle=hotfix)
    assert begun.get("ok"), begun
    hotfix_run = begun.get("run")
    hotfix_run_id = str(hotfix_run["id"] if isinstance(hotfix_run, dict)
                        else hotfix_run)
    hotfix_head = sbp.head_of(root)
    _store_verify_pass(root, hotfix_run_id, "review-system", 1,
                       [_verify_finding("code:hotfix-only", "medium",
                                        "src/hotfix.py",
                                        title="The hotfix cycle's own finding")])
    # The measured rounds of the release perimeter, the hotfix run's own
    # among them: one staged list, each entry named by its run.
    from tests.unit import verdicts_rest_fixtures as vrf

    vrf.use_rounds(monkeypatch, [
        {"run": run, "round": 1, "sha": head1, "passed": True,
         "findings": [], "needs": {"security": False, "ui": False},
         "batches": 0, "holdout": {"seed": "", "contracts": {}}},
        {"run": run, "round": 2, "sha": head2, "passed": True,
         "findings": [], "needs": {"security": False, "ui": False},
         "batches": 0, "holdout": {"seed": "", "contracts": {}}},
        {"run": hotfix_run_id, "round": 1, "sha": hotfix_head, "passed": True,
         "findings": [], "needs": {"security": False, "ui": False},
         "batches": 0, "holdout": {"seed": "", "contracts": {}}},
    ], workflow="release")
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    assert code == 0, (out, err)
    packet = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
              / "release.md")
    text = packet.read_text(encoding="utf-8")
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix (medium): The prefix wanders" in text, text
    assert "code:hotfix-only" not in text, text
    assert "The hotfix cycle's own finding" not in text, text
    assert "src/hotfix.py" not in text, text


def test_release_packet_drops_a_key_raised_again(tmp_path, monkeypatch):
    """C1-1 (3): an advisory finding the last pass raises again is not
    listed — the pass that raised it alone is not lost, and the key a
    later pass settled prints no line either."""
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    medium_two = _verify_finding("code:nan-member", "medium", "src/nan.py",
                                 title="The NaN member raises")
    _root, _run, text = _release_world(
        tmp_path, monkeypatch,
        [blocking, medium_one, medium_two],
        [medium_one,
         _verify_finding("code:new-low", "low", "src/low.py")],
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"}])
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix" not in text, text
    assert "pass 1: code:nan-member (medium): The NaN member raises" in text
    assert "code:no-public-module" not in text, text


def test_release_packet_lists_every_key_when_the_wall_cannot_be_read(
        tmp_path, monkeypatch):
    """C1-1 (4): the walled set unreadable, the wall fails closed — every
    listed finding is its walled key with the wall's line, no key and no
    title in clear."""
    from vsdd.state import verdicts as verdicts_store

    real_rebuilt = verdicts_store.rebuilt

    def unwalled(project, subject, **kw):
        out = dict(real_rebuilt(project, subject, **kw))
        out.pop("walled", None)
        return out

    monkeypatch.setattr(verdicts_store, "rebuilt", unwalled)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    hidden = _verify_finding("code:hidden", "medium",
                             ".factory/holdout/scenarios/x.md",
                             title="The hidden scenario finding")
    _root, _run, text = _release_world(
        tmp_path, monkeypatch,
        [blocking, medium_one, hidden],
        [_verify_finding("code:new-low", "low", "src/low.py")],
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"}])
    assert "found in an earlier pass and not raised again:" in text, text
    assert text.count("details are inside the holdout wall") == 2, text
    assert "code:msg-prefix" not in text, text
    assert "The prefix wanders" not in text, text
    assert "code:hidden" not in text, text


# ------------------------------- C1-3: the sparing across the packet's blocks


def test_a_fallen_domain_finding_is_named_once(tmp_path, monkeypatch):
    """C1-3: at a specification close, a severe advisory finding that is
    both fallen and in a domain file stands in the domain block alone —
    the key once, with both ratings and the reviewer's sentence."""
    from tests.unit.test_fix_spec_close_packet import (
        _packet as spec_packet,
        _spec_world as packet_spec_world,
    )

    domain = ".factory/specs/product/domain/rules.md"
    checks = [
        [],
        [{"key": "spec:dom-k", "outcome": "not_resolved",
          "note": "the demand is smaller now"}],
    ]
    passes = [
        (1, [_spec_finding("spec:dom-k", "critical", spec_ref="BC-1",
                           repro="read it", path=domain,
                           title="the demand sits in the domain file")]),
        (2, [_spec_finding("spec:dom-k", "high", path=domain,
                           title="the demand sits in the domain file")]),
    ]
    root, code, data = packet_spec_world(tmp_path, monkeypatch, passes,
                                         claim_checks=checks)
    assert code == 0, data
    packet = spec_packet(root)
    assert "spec:dom-k" in packet
    assert packet.count("spec:dom-k") == 1, packet
    assert "rated critical by the pass before" in packet, packet
    assert ("advisory findings left open in the domain files") in packet


def test_the_summary_names_the_critical_of_two_loops(tmp_path, monkeypatch):
    """C1-3: the summary's severity is the highest across the loops, not
    the last loop's — a specification loop with a high advisory and a
    scenario loop with a critical one reads ``of severity critical``."""
    from tests.unit.test_fix_spec_close_packet import (
        _packet as spec_packet,
        _spec_world as packet_spec_world,
    )

    high = _spec_finding("spec:rule-order", "high")
    critical = _spec_finding("spec:scenario-edge", "critical",
                             path=".factory/specs/product/scenarios/edge.md")
    root, code, data = packet_spec_world(
        tmp_path, monkeypatch, [(1, [high])], scenarios=[(1, [critical])])
    assert code == 0, data
    packet = spec_packet(root)
    assert "the highest critical" in packet, packet
    assert "of severity critical" in packet, packet
    assert "of severity high" not in packet, packet


# ---- the report's ruled tests (R2): each filter of the earlier-pass read and
# ---- the cross-loop severity held alone, by a row of its own


def _leg_packet(tmp_path, monkeypatch, *, fix_files, feature_files=()):
    """The leg's shape of test_release_packet_names_earlier_pass_advisories
    without its walled finding: pass 1 leaves one blocking and two medium
    findings; the real ``vsdd story new-fix`` writes the fix story; its
    delivery's commit changes ``fix_files``; where ``feature_files`` is
    given, a second commit changes them and stands as the merged delivery
    of the world's own story, whose kind is not ``fix``; pass 2 resolves
    the blocking claim. Answers the release packet's text."""
    from vsdd.state.cycles import closure_update

    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head1 = sbp.head_of(root)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    medium_two = _verify_finding("code:nan-member", "medium", "src/nan.py",
                                 title="The NaN member raises")
    _store_verify_pass(root, run, "review-system", 1,
                       [blocking, medium_one, medium_two])
    _stand_rounds(monkeypatch, run, [(1, head1)])
    code, out, err = sbp.vsdd(root, "story", "new-fix", "--verify",
                              "--round", "1", "--run", run, "--json",
                              key=caller_key(root))
    answer = json.loads(out) if out.strip() else {}
    assert code == 0 and answer.get("ok"), f"refused: {out} {err}"
    story_id = (answer.get("units") or [])[0]["id"]

    def commit(files, subject):
        for name in files:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(f"# {subject}\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", subject)
        return sbp.head_of(root)

    def merged(base, head):
        def mutate(record: dict) -> None:
            record.setdefault("delivery", {}).update({
                "state": "merged", "base": base, "head": head,
                "merged_sha": head})
        return mutate

    head2 = commit(fix_files, "fix: the fix story's delivery")
    closure_update(root, SBP_CYCLE, "story", story_id, merged(head1, head2))
    last = head2
    if feature_files:
        # the world's own story is written with ``kind: fix``: here it is a
        # feature story, the kind the filter must leave out
        epic = f"E-{STORY[2:].split('.', 1)[0]}"
        story_file = root / ".factory" / "stories" / epic / f"{STORY}.md"
        story_text = story_file.read_text(encoding="utf-8")
        assert "kind: fix" in story_text, story_text
        story_file.write_text(story_text.replace("kind: fix", "kind: feature"),
                              encoding="utf-8")
        last = commit(feature_files, "feat: the world's own story, no fix")
        closure_update(root, SBP_CYCLE, "story", STORY, merged(head2, last))
    _store_verify_pass(root, run, "review-system", 2,
                       [_verify_finding("code:new-low", "low", "src/low.py")],
                       checks=[{"key": "code:no-public-module",
                                "outcome": "resolved", "note": "delivered"}])
    _stand_rounds(monkeypatch, run, [(1, head1), (2, last)])
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    assert code == 0, (out, err)
    packet = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
              / "release.md")
    assert packet.exists(), f"no packet: {out}"
    return packet.read_text(encoding="utf-8")


def test_release_packet_drops_a_finding_a_fix_storys_commit_touched(
        tmp_path, monkeypatch):
    """ORCH-770, the rider's own test: an advisory finding whose location a
    delivered fix story's commit changed is not listed — it was handed to a
    fixer — and the advisory finding at a path the commit left alone still
    is."""
    text = _leg_packet(tmp_path, monkeypatch,
                       fix_files=("src/math.py", "src/message.py"))
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix" not in text, text
    assert "pass 1: code:nan-member (medium): The NaN member raises" in text


def test_release_packet_keeps_a_finding_only_a_story_of_another_kind_touched(
        tmp_path, monkeypatch):
    """ORCH-770: only a fix story's delivery counts as ``a fix story's
    commit touched it at its location`` — a merged delivery of a story of
    another kind that changes an advisory finding's file hands the finding
    to no fixer, and the packet still lists it."""
    text = _leg_packet(tmp_path, monkeypatch, fix_files=("src/math.py",),
                       feature_files=("src/nan.py",))
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix (medium): The prefix wanders" in text
    assert "pass 1: code:nan-member (medium): The NaN member raises" in text


def test_release_packet_lists_no_blocking_finding_of_an_earlier_pass(
        tmp_path, monkeypatch):
    """C1-1 (a): a release close blocked at its cap — pass 1 raises a
    blocking finding and an advisory one, no later pass raises or settles
    either — names the blocking finding in its own ``blocking:`` line and
    never under the earlier passes: the judged advisory bucket alone is
    listed, whatever the later-pass filters leave."""
    from vsdd.state import verdicts as verdicts_store

    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head = sbp.head_of(root)
    passes = int(verdicts_store.cap_of(root, "verify") or 3) + 1
    _store_verify_pass(root, run, "review-system", 1, [
        _verify_finding("code:still-open", "high", "src/held.py",
                        spec_ref="VP-002"),
        _verify_finding("code:kept-medium", "medium", "src/kept.py",
                        title="The kept medium"),
    ])
    for number in range(2, passes + 1):
        _store_verify_pass(root, run, "review-system", number, [])
    _stand_rounds(monkeypatch, run,
                  [(number, head) for number in range(1, passes + 1)])
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    assert code == 0, (out, err)
    text = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
            / "release.md").read_text(encoding="utf-8")
    assert "the cycle is NOT verified at" in text, text
    assert "blocking: code:still-open (high)" in text, text
    assert "pass 1: code:still-open" not in text, text
    assert "pass 1: code:kept-medium (medium): The kept medium" in text, text


def test_release_packet_drops_a_key_a_later_claim_check_settled(
        tmp_path, monkeypatch):
    """C1-1 (a): an advisory finding of pass 1 that pass 2 does not raise
    again but whose claim pass 2's check marks resolved is settled, not
    lost — it prints no line; its fellow no pass answered is listed."""
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    medium_two = _verify_finding("code:nan-member", "medium", "src/nan.py",
                                 title="The NaN member raises")
    _root, _run, text = _release_world(
        tmp_path, monkeypatch,
        [blocking, medium_one, medium_two],
        [_verify_finding("code:new-low", "low", "src/low.py")],
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"},
                {"key": "code:msg-prefix", "outcome": "resolved",
                 "note": "the prefix stands"}])
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix" not in text, text
    assert "pass 1: code:nan-member (medium): The NaN member raises" in text


def test_release_packet_never_names_a_later_cycles_earlier_pass(
        tmp_path, monkeypatch):
    """C1-1 (b): the hotfix cycle's verify run starts a whole second after
    the product's — the store's order of the two runs is their start, no
    chance of a run id's suffix — and holds two passes, the first with an
    advisory finding its second does not raise again: the very shape the
    block lists. The product cycle's release packet names it nowhere."""
    import time

    from vsdd.state import locks

    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head1 = sbp.head_of(root)
    blocking = _verify_finding("code:no-public-module", "high", "src/math.py",
                               spec_ref="VP-001")
    medium_one = _verify_finding("code:msg-prefix", "medium",
                                 "src/message.py", title="The prefix wanders")
    _store_verify_pass(root, run, "review-system", 1,
                       [blocking, medium_one])
    _store_verify_pass(root, run, "review-system", 2,
                       [_verify_finding("code:new-low", "low", "src/low.py")],
                       checks=[{"key": "code:no-public-module",
                                "outcome": "resolved", "note": "delivered"}])
    head2 = sbp.head_of(root)
    hotfix = sbp.open_hotfix(root)
    time.sleep(1.2)
    begun = locks.run_begin(
        root, scope=locks.lock_scope(root, branch="hotfix-test"),
        workflow="verify", subject="", session=spp.SESSION_ID, cycle=hotfix)
    assert begun.get("ok"), begun
    hotfix_run = begun.get("run")
    hotfix_run_id = str(hotfix_run["id"] if isinstance(hotfix_run, dict)
                        else hotfix_run)
    hotfix_head = sbp.head_of(root)
    _store_verify_pass(root, hotfix_run_id, "review-system", 1,
                       [_verify_finding("code:hotfix-only", "medium",
                                        "src/hotfix.py",
                                        title="The hotfix cycle's own finding")])
    _store_verify_pass(root, hotfix_run_id, "review-system", 2, [])
    verdicts_rest_fixtures.use_rounds(monkeypatch, [
        {"run": one_run, "round": number, "sha": sha, "passed": True,
         "findings": [], "needs": {"security": False, "ui": False},
         "batches": 0, "holdout": {"seed": "", "contracts": {}}}
        for one_run, number, sha in ((run, 1, head1), (run, 2, head2),
                                     (hotfix_run_id, 1, hotfix_head),
                                     (hotfix_run_id, 2, hotfix_head))
    ], workflow="release")
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    assert code == 0, (out, err)
    text = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
            / "release.md").read_text(encoding="utf-8")
    assert "code:hotfix-only" not in text, text
    assert "The hotfix cycle's own finding" not in text, text
    assert "found in an earlier pass and not raised again:" in text, text
    assert "pass 1: code:msg-prefix (medium): The prefix wanders" in text, text


def test_the_summary_names_the_highest_severity_not_the_last_loops(
        tmp_path, monkeypatch):
    """C1-3: the critical advisory finding stands in the specification
    loop and the high one in the scenario loop, the last the close reads —
    the summary names ``critical``, the highest across the loops, and each
    loop's head line names its own highest."""
    from tests.unit.test_fix_spec_close_packet import (
        _packet as spec_packet,
        _spec_world as packet_spec_world,
    )

    critical = _spec_finding("spec:rule-order", "critical")
    high = _spec_finding("spec:scenario-edge", "high",
                         path=".factory/specs/product/scenarios/edge.md")
    root, code, data = packet_spec_world(
        tmp_path, monkeypatch, [(1, [critical])], scenarios=[(1, [high])])
    assert code == 0, data
    lines = spec_packet(root).splitlines()
    summary_line = next(line for line in lines
                        if line.startswith("the specification is ready to "
                                           "approve"))
    assert summary_line == ("the specification is ready to approve; 2 "
                            "findings, the highest of severity critical, "
                            "were taken as advisory and are listed below")
    assert ("- the review converged (clean): 1 pass, 1 round used; "
            "1 advisory, the highest critical") in lines, lines
    assert ("- the scenario review converged (clean): 1 pass, 1 round used; "
            "1 advisory, the highest high") in lines, lines


def test_the_summary_names_the_highest_severity_within_one_loop(
        tmp_path, monkeypatch):
    """(T3), one loop: a specification loop holding a critical and a high
    advisory finding — the counted findings differ in severity inside the
    one loop, and the summary says the count and the highest, not the count
    under the highest as if all of it were of that severity."""
    from tests.unit.test_fix_spec_close_packet import (
        _packet as spec_packet,
        _spec_world as packet_spec_world,
    )

    critical = _spec_finding("spec:rule-order", "critical")
    high = _spec_finding("spec:rule-two", "high")
    root, code, data = packet_spec_world(tmp_path, monkeypatch,
                                         [(1, [critical, high])])
    assert code == 0, data
    lines = spec_packet(root).splitlines()
    summary_line = next(line for line in lines
                        if line.startswith("the specification is ready to "
                                           "approve"))
    assert summary_line == ("the specification is ready to approve; 2 "
                            "findings, the highest of severity critical, "
                            "were taken as advisory and are listed below"), lines
    assert ("- the review converged (clean): 1 pass, 1 round used; "
            "2 advisory, the highest critical") in lines, lines
    assert ("- advisory: spec:rule-order (critical, advisory): "
            "The spec:rule-order") in lines, lines
    assert "- advisory: spec:rule-two (high, advisory): The spec:rule-two" \
        in lines, lines


def test_a_fault_of_the_earlier_passes_read_is_said_by_the_packets_line(
        tmp_path, monkeypatch):
    """C1-1 (c), ruled way (i) (T1): the verdict store's read of the judged
    cycle's earlier passes faults — the packet's review section says it with
    the one line ``the earlier review passes could not be read``, nothing is
    put into the answer's error and no answer moves: ok true, the error
    empty, the release decision opened, no block, no word of a finding and
    no word of the fault's own text, which may name a record's file."""
    from vsdd.state import verdicts as verdicts_store
    from vsdd.state.store import StoreCorrupt

    real_rebuilt = verdicts_store.rebuilt

    def faulted(project, subject, **kw):
        if kw.get("cycle"):
            raise StoreCorrupt("corrupt", "a step record does not parse")
        return real_rebuilt(project, subject, **kw)

    monkeypatch.setattr(verdicts_store, "rebuilt", faulted)
    root = _verify_world(tmp_path, monkeypatch)
    run = _open_run(root)
    head = sbp.head_of(root)
    _store_verify_pass(root, run, "review-system", 1, [
        _verify_finding("code:no-public-module", "high", "src/math.py",
                        spec_ref="VP-001"),
        _verify_finding("code:msg-prefix", "medium", "src/message.py",
                        title="The prefix wanders"),
    ])
    _store_verify_pass(root, run, "review-system", 2,
                       [_verify_finding("code:new-low", "low", "src/low.py")],
                       checks=[{"key": "code:no-public-module",
                                "outcome": "resolved", "note": "delivered"}])
    _stand_rounds(monkeypatch, run, [(1, head), (2, head)])
    verdicts_rest_fixtures.use_items(monkeypatch, [], perimeter="release")
    _code, out, _err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                                "--json")
    data = json.loads(out)
    assert data["ok"] is True, data
    assert data["error"] == "", data
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    text = (root / ".factory" / "cycles" / SBP_CYCLE / "decisions"
            / "release.md").read_text(encoding="utf-8")
    assert "the cycle is verified at" in text, text
    assert text.count("the earlier review passes could not be read") == 1, text
    assert "found in an earlier pass" not in text, text
    assert "code:msg-prefix" not in text, text
    assert "a step record does not parse" not in text, text


def test_the_wall_fault_world_answers_as_the_base(tmp_path, monkeypatch):
    """T1 (1): the world of the landed test test_fix_release_decision_ref.py
    ::test_the_wall_fails_closed_when_the_walled_set_cannot_be_read, its
    stand-in for the reader taking every keyword the real reader takes: a
    fault of the walled set's read leaves the close's answer the base's —
    exit 0, ok true, the error empty, the release decision opened — and the
    packet says once that the earlier review passes could not be read, with
    no word of a finding and none of the fault's own text."""
    from tests.unit import test_fix_release_decision_ref as frd
    from vsdd.state import verdicts as verdicts_store
    from vsdd.state.store import StoreCorrupt

    root = frd._prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    real_rebuilt = verdicts_store.rebuilt

    def faulted(project, subject, *, workflow="story", **kw):
        if workflow == "verify":
            raise StoreCorrupt("corrupt", "a step record does not parse")
        return real_rebuilt(project, subject, workflow=workflow, **kw)

    monkeypatch.setattr(verdicts_store, "rebuilt", faulted)
    fault = frd._finding(frd.CAP_KEY, scope="system", category="code",
                         owner="implementer", spec_ref="BC-1.01.003",
                         title="spread still raises the builtin message")
    code, data, _err = frd._close_with(root, monkeypatch, [fault], head=head,
                                       cap=True)
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["error"] == "", data
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    text = (root / ".factory" / "cycles" / frd.CYCLE / "decisions"
            / "release.md").read_text(encoding="utf-8")
    assert text.count("the earlier review passes could not be read") == 1, text
    assert "a step record does not parse" not in text, text


def test_a_waived_finding_is_not_taken_as_advisory(tmp_path, monkeypatch):
    """(T2) (1): one finding of severity high the person waived and one
    unanchored finding of severity high beside it — the waived key stands in
    no advisory line, the head line's clause counts one and names the
    unwaived severity, and the summary's sentence counts one: on the mark
    before the cure both were counted and both named."""
    from tests.unit import test_co_final_product_190_round as r190
    from vsdd.state.decisions import decision_open, settle_decision

    def waive_iter(root, _run_id):
        decision_open(root, cycle=r190.spp.CYCLE, kind="finding",
                      subject="spec",
                      packet="# the specification review's findings")
        settle_decision(root, f"finding.spec@{r190.spp.CYCLE}", "waive",
                        [("key", r190.ITER)], "the person waives it",
                        r190.spp.SESSION_ID)

    root, code, data = r190._spec_world(
        tmp_path, monkeypatch,
        r190._capped(r190._finding(r190.ITER, r190.ITER_TITLE),
                     _spec_finding("spec:vp-002-claim", "high")),
        before_checkpoint=waive_iter)
    packet = r190._packet(root)
    assert r190._head_line(root) == (
        "the specification is ready to approve; 1 finding of severity high "
        "was taken as advisory and is listed below"), packet
    assert ("1 advisory, the highest high") in packet, packet
    assert ("advisory: spec:vp-002-claim (high, advisory): "
            "The spec:vp-002-claim") in packet, packet
    assert f"advisory: {r190.ITER} " not in packet, packet
    assert f"advisory: {r190.CLAIM} " not in packet, packet


def test_a_close_whose_severe_advisories_are_all_waived_prints_the_base(
        tmp_path, monkeypatch):
    """(T2) (2): both severe advisory findings waived on finding.spec — the
    packet is the base's byte for byte: the summary is ``the specification
    is ready to approve`` alone, the head line carries no clause and no
    advisory line stands (the landed test
    test_a_capped_review_whose_findings_are_all_waived_approves_bare's own
    world, its builders read and not changed)."""
    from tests.unit import test_co_final_product_190_round as r190
    from vsdd.state.decisions import decision_open, settle_decision

    def waive_both(root, _run_id):
        decision_open(root, cycle=r190.spp.CYCLE, kind="finding",
                      subject="spec",
                      packet="# the specification review's findings")
        settle_decision(root, f"finding.spec@{r190.spp.CYCLE}", "waive",
                        [("key", r190.ITER), ("key", r190.CLAIM)],
                        "the person waives both", r190.spp.SESSION_ID)

    root, code, data = r190._spec_world(
        tmp_path, monkeypatch,
        r190._capped(r190._finding(r190.ITER, r190.ITER_TITLE),
                     r190._finding(r190.CLAIM, r190.CLAIM_TITLE)),
        before_checkpoint=waive_both)
    packet = r190._packet(root)
    assert r190._head_line(root) == "the specification is ready to approve", \
        packet
    assert "advisory" not in packet, packet
