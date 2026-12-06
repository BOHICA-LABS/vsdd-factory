"""ORCH-755 (the round fix-feature-close-packet): the feature frame's
standard-route close prints the tool's own verdict of both review loops,
through the same functions the specification's close has used since
ORCH-686 (``packet.close_review``, ``packet.store_review_verdict``), and
the feature closure stores the verdict.

Measured on the base e531b553 (2026-12-06), in the landed arrangement of
``tests/unit/test_wf_feature_close.py`` (the imported project, the real
survey, ``vsdd feature route`` answering standard, the dumped records of
the scenario ``stdFresh`` stored through the real hook runner, the real
checkpoint), the unit's own review loop carrying two high findings in each
of three passes: the tool's verdict at (workflow ``feature``, subject
``''``) was blocked, cap, 3 passes, 3 rounds used, both findings blocking;
``vsdd checkpoint feature --run <id> --json`` answered exit 0, status
``needs_human``, decisions ``[spec]`` with the summary 'the specification
is ready to approve'; the packet's review section was the one declared
line 'no open finding stands against the feature'; the closure was closed
and held no ``verdict`` key. The same words on the converged world and on
the world whose scenario loop sat at its cap. (The play:
.orch/fix-feature-close-packet-join/measure/, worlds f01 to f07.)

Every case runs the real survey and the real checkpoint on the imported
project of the landed builders, the checkpoint in process through the
dispatcher with a scratch HOME, the dumped step records stored through the
real hook runner and the scenario loop's records through
``steps.store_step`` (the hook runner grounds a finding in a file that
must exist, and a walled finding's file lies inside the holdout wall). No
case starts a session or reaches a network."""

from __future__ import annotations

import json

from tests.unit.importer_layouts import legacy_project, run_import
from tests.unit.survey_plan_project import caller_key, encode
from tests.unit.test_wf_feature_close import (
    SESSION,
    _add_legacy_domain,
    _dump_stdfresh,
    _vsdd,
)

#: The line the feature frame's packet printed as the review on the base
#: (the declared line of ``PACKET_SECTIONS``; it stays the line of a detail
#: that carries no review, and stands nowhere on a close that carries one).
PLACEHOLDER = "no open finding stands against the feature"

PRODUCT_KEY = "code:specs:f1"
PRODUCT_TITLE = "The contract names no invariant"
ARCH_KEY = "code:specs:f2"
ARCH_TITLE = "The contract's error path contradicts SS-01"

#: The scenario loop's walled finding (topics/walled-findings.md): located
#: under ``.factory/holdout/``, printed as its walled key and severity and
#: never in clear.
WALLED_KEY = "scenarios:hs-001-two-readings"
WALLED_TITLE = "the clause of .factory/holdout/HS-001.md reads two ways"
SECRETS = (WALLED_KEY, WALLED_TITLE, "HS-001", ".factory/holdout",
           "reads two ways")


def _finding(key: str, title: str, *, severity: str = "high",
             path: str = ".factory/specs/architecture/SS-01.md") -> dict:
    """One located review finding of the feature run, grounded and owned."""
    return {"key": key, "title": title, "severity": severity,
            "category": "code", "scope": "spec", "owner": "product-owner",
            "location": {"path": path, "line_start": 1, "line_end": 2},
            "spec_ref": "BC-1", "repro": "read it", "observed": "wrong",
            "expected": "right"}


def _walled() -> dict:
    return _finding(WALLED_KEY, WALLED_TITLE,
                    path=".factory/holdout/HS-001.md")


def _feature_world(tmp_path, *, own_product, own_architecture, own_passes,
                   scen_findings=(), scen_passes=1, before_checkpoint=None):
    """The landed arrangement of ``test_wf_feature_close.py``: the imported
    project, the real survey, the standard route, the dumped ``stdFresh``
    records stored through the real hook runner — the unit's own loop
    carrying ``own_product`` (the product reviewer's finding) and
    ``own_architecture`` (the architecture reviewer's) in each of
    ``own_passes`` passes — and the scenario loop's ``scen_findings``
    stored through ``steps.store_step`` in ``scen_passes`` passes; then the
    real checkpoint. Returns ``(root, exit code, the answer, cycle)``."""
    from tests.hooks.origin_steps import SHIPPED_ROW, session as origin_session
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env
    from vsdd.hooks.gitfs import head_sha
    from vsdd.hooks.model import RuleEntry
    from vsdd.state import steps as steps_store

    root = legacy_project(tmp_path, "flat-slugs")
    _add_legacy_domain(root)
    code, data = run_import(root)
    assert code == 0, data
    key = caller_key(root, session=SESSION)
    code, out, err = _vsdd(root, key, "survey", "feature", "--request-uri",
                           encode("The change"), "--intent", "feature",
                           "--wait", "540", "--json", home=tmp_path)
    assert code == 0, (code, err, out[:400])
    answer = json.loads(out)
    run_id, cycle = answer["run_id"], answer["cycle"]

    delta = tmp_path / "delta.json"
    delta.write_text(json.dumps({
        "intent": "feature", "severity": "medium",
        "contracts_changed": ["BC-1.02.003"], "contracts_added": [],
        "modules": ["auth"], "critical_modules": [], "cross_repo": [],
        "ui": False, "files_estimate": 4,
    }), encoding="utf-8")
    code, out, err = _vsdd(root, key, "feature", "route", "--run", run_id,
                           "--delta-file", str(delta), "--wait", "540",
                           "--json", home=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["route"] == "standard", json.loads(out)

    code, out, err = _vsdd(root, key, "gate", "spec", "--cycle", cycle,
                           "--wait", "540", "--json", home=tmp_path)
    assert code == 0, (err, out[:400])
    check = json.loads(out)
    live_items = [one for part in ("product", "architecture", "ux")
                  for one in ((check.get("metrics") or {}).get("items") or {}).get(part, [])
                  if isinstance(one, str)]
    live_sha = str(check.get("sha", ""))

    row = RuleEntry(id="step-results",
                    on=(("PreToolUse", ("StructuredOutput",)),), kind="gate",
                    fail="closed", locked=True, rewrites=True,
                    summary="the step-results row the ORCH-755 test stores "
                            "the records through")
    dumped = _dump_stdfresh()

    session_keys = origin_session(tmp_path, root, session_id=SESSION,
                                  agent_id="agent-close", run=run_id)

    def send(record, agent_type):
        payload = {"hook_event_name": "PreToolUse",
                   "tool_name": "StructuredOutput", "session_id": SESSION,
                   "agent_type": agent_type, "agent_id": "agent-close",
                   "cwd": str(root), "tool_input": record}
        payload.update(session_keys)
        code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, row),
                                  env=base_env(root))
        assert code == 0, (record["step"]["name"], out[:400], err[:200])

    for call in dumped["calls"]:
        result = call["result"] or {}
        if not result.get("step") or result["step"].get("workflow") != "feature":
            continue
        record = json.loads(json.dumps(result))
        record["step"]["run"] = run_id
        name = str(record["step"]["name"])
        record["gates"] = []
        if record["step"]["subject"] == "" and name.startswith("review-"):
            record["data"]["coverage"] = [
                {"item": one, "state": "checked", "note": "shown"}
                for one in live_items]
            record["data"]["reviewed_sha"] = live_sha
            record["head"] = live_sha
            mine = own_product if "-product-" in name else own_architecture
            record["data"]["findings"] = list(mine)
            send(record, call["agent_type"])
            for extra in range(2, own_passes + 1):
                more = json.loads(json.dumps(record))
                more["step"]["name"] = name.replace("-p1", f"-p{extra}")
                more["step"]["pass"] = extra
                send(more, call["agent_type"])
            continue
        if name.startswith("review-"):
            # the scenario loop: stored through the real store, the hook
            # runner grounding a finding in a file that must exist
            record["data"]["findings"] = list(scen_findings)
            for number in range(1, scen_passes + 1):
                more = json.loads(json.dumps(record))
                more["step"]["name"] = name.replace("-p1", f"-p{number}")
                more["step"]["pass"] = number
                steps_store.store_step(root, more, call["agent_type"],
                                       head_sha(root))
            continue
        send(record, call["agent_type"])
    if before_checkpoint is not None:
        before_checkpoint(root, cycle)
    code, out, err = _vsdd(root, key, "checkpoint", "feature", "--run",
                           run_id, "--json", home=tmp_path)
    assert out.strip(), (code, err)
    return root, code, json.loads(out), cycle


def _capped(count):
    return [(pass_, list(count)) for pass_ in (1, 2, 3)]


def _packet(root, cycle: str, ident: str = "spec") -> str:
    return (root / ".factory" / "cycles" / cycle / "decisions"
            / f"{ident}.md").read_text(encoding="utf-8")


def _closure(root, cycle: str, workflow: str = "feature", subject: str = ""):
    from vsdd.state.cycles import closure_read

    return closure_read(root, cycle, workflow, subject) or {}


def _review_section(packet: str) -> list:
    """The packet's review section: from the verdict's first line to the
    blank line that ends the section."""
    lines = packet.splitlines()
    starts = [at for at, line in enumerate(lines)
              if line.startswith("- the review ")]
    assert starts, packet
    section = []
    for line in lines[starts[0]:]:
        if not line.strip():
            break
        section.append(line)
    return section


def _status(root, tmp_path):
    key = caller_key(root, session=SESSION)
    code, out, err = _vsdd(root, key, "status", "--json", home=tmp_path)
    assert code == 0, (err, out[:400])
    return json.loads(out)


# ---------------------------------------------------------------- the cases


def test_a_capped_feature_review_names_the_cap_the_count_and_each_finding(
        tmp_path):
    """(1) The unit's own loop at its cap, the product reviewer raising one
    finding and the architecture reviewer another, three passes. The
    summary names the cap and the count of 2; the section holds the
    verdict's line and both findings with key, severity and title; the
    declared line stands nowhere; the closure holds ``verdict`` blocked,
    3 passes, 3 rounds used. RED ON THE BASE e531b553: 'the specification
    is ready to approve', the declared line as the review, no verdict."""
    root, code, data, cycle = _feature_world(
        tmp_path,
        own_product=[_finding(PRODUCT_KEY, PRODUCT_TITLE)],
        own_architecture=[_finding(ARCH_KEY, ARCH_TITLE)],
        own_passes=3)
    assert code == 0, data
    assert data["ok"] is True, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root, cycle)
    lines = packet.splitlines()
    assert lines[2] == ("the specification's review stopped at its cap with "
                        "2 findings open"), packet
    assert "ready to approve" not in packet, packet
    assert PLACEHOLDER not in packet, packet
    section = _review_section(packet)
    head = "- the review blocked (cap): 3 passes, 3 rounds used"
    product = f"- blocking: {PRODUCT_KEY} (high): {PRODUCT_TITLE}"
    architecture = f"- blocking: {ARCH_KEY} (high): {ARCH_TITLE}"
    for line in (head, product, architecture):
        assert line in section, (line, packet)
    assert section.index(head) < min(section.index(product),
                                     section.index(architecture)), packet
    assert section[0] == head, section
    assert section[-1].startswith("- the scenario review"), section
    closure = _closure(root, cycle)
    assert closure.get("state") == "closed", closure
    verdict = closure.get("verdict")
    assert isinstance(verdict, dict), closure
    assert verdict["outcome"] == "blocked", verdict
    assert verdict["passes"] == 3, verdict
    assert verdict["rounds_used"] == 3, verdict


def test_a_converged_feature_close_says_so_in_one_line_a_loop(tmp_path):
    """(2) Both loops converged in one clean pass each: 'ready to approve',
    one line a loop in the section, no finding line, and the closure's
    verdict converged, 1 pass. RED ON THE BASE: the declared line stood as
    the review, and no verdict was stored."""
    root, code, data, cycle = _feature_world(tmp_path, own_product=[],
                                             own_architecture=[],
                                             own_passes=1)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root, cycle)
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    assert PLACEHOLDER not in packet, packet
    assert _review_section(packet) == [
        "- the review converged (clean): 1 pass, 1 round used",
        "- the scenario review converged (clean): 1 pass, 1 round used",
    ], packet
    verdict = _closure(root, cycle).get("verdict")
    assert isinstance(verdict, dict), _closure(root, cycle)
    assert verdict["outcome"] == "converged", verdict
    assert verdict["passes"] == 1 and verdict["rounds_used"] == 1, verdict


def test_a_capped_scenario_loop_masks_its_finding(tmp_path):
    """(3) The scenario loop at its cap over a walled finding, the unit's
    own loop converged: the summary names the cap, the section holds the
    scenario loop's line and the finding as its walled key and severity,
    and the key, the title and the holdout path stand in clear nowhere —
    not in the packet, the decision record, the closure, the checkpoint's
    answer or the status. RED ON THE BASE: no scenario line, no count."""
    from vsdd.state.decisions import decision_read
    from vsdd.state.verdicts import walled_key

    root, code, data, cycle = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1,
        scen_findings=[_walled()], scen_passes=3)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = _packet(root, cycle)
    assert packet.splitlines()[2] == ("the specification's review stopped at "
                                      "its cap with 1 finding open"), packet
    section = _review_section(packet)
    head = "- the scenario review blocked (cap): 3 passes, 3 rounds used"
    masked = (f"- blocking: {walled_key(WALLED_KEY)} (high): "
              "details are inside the holdout wall")
    assert head in section, packet
    assert masked in section, packet
    record = json.dumps(decision_read(root, f"spec@{cycle}") or {})
    closure = json.dumps(_closure(root, cycle))
    status = json.dumps(_status(root, tmp_path))
    for text in (packet, record, closure, json.dumps(data), status):
        for secret in SECRETS:
            assert secret not in text, (secret, text)


def test_a_waived_finding_is_not_printed_as_blocking(tmp_path):
    """(4) The person waived the product reviewer's finding on
    ``finding.feature``, the decision unit: the packet's count is the one
    finding left open and the waived one is not printed as blocking.
    RED ON THE BASE: the count was not read at all."""
    from vsdd.state.decisions import decision_open, settle_decision

    def waive(root, cycle):
        decision_open(root, cycle=cycle, kind="finding", subject="feature",
                      packet="# the feature review's findings")
        settle_decision(root, f"finding.feature@{cycle}", "waive",
                        [("key", PRODUCT_KEY)], "the person waives it",
                        SESSION)

    root, code, data, cycle = _feature_world(
        tmp_path,
        own_product=[_finding(PRODUCT_KEY, PRODUCT_TITLE)],
        own_architecture=[_finding(ARCH_KEY, ARCH_TITLE)],
        own_passes=3, before_checkpoint=waive)
    assert code == 0, data
    packet = _packet(root, cycle)
    assert packet.splitlines()[2] == ("the specification's review stopped at "
                                      "its cap with 1 finding open"), packet
    section = _review_section(packet)
    assert f"- blocking: {ARCH_KEY} (high): {ARCH_TITLE}" in section, packet
    assert not [line for line in section
                if line.startswith(f"- blocking: {PRODUCT_KEY}")], packet


def test_a_fast_route_closes_with_no_decision_and_no_verdict(
        tmp_path, monkeypatch):
    """(5) A fast route runs no review: its close opens no decision
    (``decision_kind`` answers ``''``, D8) and, with no counted pass, its
    closure stores no verdict — as on the base. GREEN ON THE BASE: the
    bound that nothing moves."""
    from tests.unit.story_ready import make_project
    from tests.unit.test_route_row12_fast import _deliver, _feature_cycle
    from vsdd.state import gate_evidence
    from vsdd.state.runs import run_open

    root = make_project(tmp_path)
    cid = _feature_cycle(root, "trivial")
    _deliver(root, cid)
    run = run_open(root, workflow="feature", cycle=cid, session=SESSION,
                   subject="", request="")
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec",
                        lambda root_, subject, run_, wait=0, retry="":
                        {"ok": True, "passed": True, "state": "ok",
                         "error": ""})
    from tests.unit import survey_plan_project as spp

    key = caller_key(root, session=SESSION)
    code, out, err = spp.vsdd(root, "checkpoint", "feature", "--run",
                              run["id"], "--json", key=key, tmp=tmp_path)
    data = json.loads(out) if out.strip() else {}
    assert code == 0, (data, err[-400:])
    assert data.get("status") == "done", data
    assert data.get("decisions") == [], data
    closure = _closure(root, cid)
    assert closure.get("state") == "closed", closure
    assert "verdict" not in closure, closure


def test_the_landed_close_world_stays_the_landed_tests(tmp_path):
    """(6) The landed test's own world — one low finding, one pass — closes
    ``needs_human`` with the decision ``spec``, as the landed test asserts;
    the verdict is converged (a low finding is advisory), the summary is
    'ready to approve' and the closure stores the converged verdict."""
    low = _finding("code:specs:n1", PRODUCT_TITLE, severity="low")
    root, code, data, cycle = _feature_world(tmp_path, own_product=[low],
                                             own_architecture=[],
                                             own_passes=1)
    assert code == 0, data
    assert data["status"] == "needs_human", data
    assert any(row.get("kind") == "spec" for row in data["decisions"]), data
    packet = _packet(root, cycle)
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    verdict = _closure(root, cycle).get("verdict")
    assert isinstance(verdict, dict), _closure(root, cycle)
    assert verdict["outcome"] == "converged", verdict


def test_the_review_loops_table_holds_the_feature_row_and_the_others():
    """(7) ``packet.REVIEW_LOOPS`` holds the row of ``feature`` — the unit's
    own loop at the records' subject and the scenario loop at
    ``scenarios``, as the stages row reads them — and the rows of ``spec``,
    ``ingest`` and ``plan`` as they stood. The rows are named, not counted
    (ORCH-69). RED ON THE BASE: no row of ``feature``."""
    from vsdd.state.surveys.packet import REVIEW_LOOPS

    assert REVIEW_LOOPS["feature"] == (("", None), ("scenario", "scenarios"))
    assert REVIEW_LOOPS["spec"] == (("", None), ("scenario", "scenarios"))
    assert REVIEW_LOOPS["ingest"] == (("", None),)
    assert REVIEW_LOOPS["plan"] == (("", None),)


def test_a_hotfix_beside_an_open_standard_cycle_closes_clean(
        tmp_path, monkeypatch):
    """(8) A hotfix that closes while a standard feature cycle is open —
    the standard world's own loop converged in one clean pass, ``feature-1``
    open with its ``spec`` decision waiting — answers exit 0, ok true,
    status ``done``, decisions ``[]``, and the hotfix cycle's feature
    closure holds no ``verdict`` key: a fast route answers as on the base
    (the ruling's bound (7)). RED ON THE MARK f74f0000 (the round without
    the fast-route guard): the fast close read the standard cycle's counted
    review pass with no cycle scope, the close found the unit closures of
    both cycles and the checkpoint answered exit 1, ok false, 'the review
    verdict could not be stored in the closure: feature. has closure
    records in feature-1, hotfix-1' (fix-feature-close-packet-C1-1)."""
    from tests.unit import survey_build_project as sbp
    from tests.unit import survey_plan_project as spp
    from vsdd.state import gate_evidence
    from vsdd.state.cycles import closure_update, cycle_open, cycle_read
    from vsdd.state.cycles import cycle_write
    from vsdd.state.requests import request_new
    from vsdd.state.runs import run_open

    root, code, data, standard = _feature_world(
        tmp_path, own_product=[], own_architecture=[], own_passes=1)
    assert code == 0, data
    assert data["status"] == "needs_human", data

    req = request_new(root, title="The hotfix", body="A hotfix\n")
    opened = cycle_open(root, kind="hotfix", title="The hotfix",
                        request=str(req["id"]))
    cid = str(opened["id"])
    assert cid == "hotfix-1", cid  # the world the finding measured
    written = dict(cycle_read(root, cid))
    written["route"] = "hotfix"
    cycle_write(root, written)
    sbp.admit(root, cid, "S-9.01")
    closure_update(root, cid, "story", "S-9.01",
                   lambda rec: rec.update({"delivery": {"merged_sha": "a" * 40}}))
    run = run_open(root, workflow="feature", cycle=cid, session=SESSION,
                   subject="", request="")

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec",
                        lambda root_, subject, run_, wait=0, retry="":
                        {"ok": True, "passed": True, "state": "ok",
                         "error": ""})

    key = caller_key(root, session=SESSION)
    code, out, err = spp.vsdd(root, "checkpoint", "feature", "--run",
                              run["id"], "--json", key=key, tmp=tmp_path)
    data = json.loads(out) if out.strip() else {}
    assert code == 0, (data, err[-400:])
    assert data.get("ok") is True, data
    assert data.get("status") == "done", data
    assert data.get("decisions") == [], data
    closure = _closure(root, cid)
    assert closure.get("state") == "closed", closure
    assert "verdict" not in closure, closure
    # the standard cycle's own closure keeps what its close stored
    assert _closure(root, standard).get("verdict") is not None, standard
