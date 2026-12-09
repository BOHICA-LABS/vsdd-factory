"""The packet sections the frames declare, the blocked packet, and the
who-settles sentence (ORCH-112, ORCH-166, ORCH-181, ORCH-185, ORCH-206;
the light round fix-packet-sections).

Order of the ingest's packet is measured here in the unit (a live ingest
run and its records), and the sentence of the survey's refusal and the
retry note's ride to ``config.guidance`` through the real survey and the
real ``vsdd decide``.
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path

import pytest

from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from .survey_plan_project import step_record

FIXTURES = Path(__file__).parent / "fixtures" / "packet_sections"

#: The eight placeholder lines of the first drawing, for a frame that fills
#: none of them (ORCH-112's measured packet).
_EIGHT = (
    "the decided step returned no decided",
    "the changed step returned no changed",
    "the issues step returned no issues",
    "the recommended step returned no recommended",
    "the toolchain step returned no toolchain",
    "the estimate step returned no estimate",
    "the ideas step returned no ideas",
    "the assessment step returned no assessment",
)

SETTLE_SENTENCE = (
    "A person settles this: type /vsdd-factory:decide {ident} <choice> in the "
    "session, or run vsdd decide {ident} <choice> in a terminal."
)



def _mounted(tmp_path, name="proj"):
    """The plain initialised project the status checks drive (the
    arrangement of test_status_checks.py: _mounted + open_cycle +
    approve_spec)."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from _fresh_repo import repo

    root = repo(tmp_path, name)
    from _repo import run_init

    run_init(root, "init")
    return root


def _run(root, workflow: str = "ingest") -> str:
    from vsdd.state.runs import run_open

    record = run_open(root, workflow=workflow, cycle="_standing", session="sess-ps",
                      subject="", request="")
    return str(record["id"])


def _toolchain_body() -> str:
    return TOOLCHAIN_REFUSED


TOOLCHAIN_VALID = (FIXTURES / "toolchain-commands.toml").read_text(encoding="utf-8")
TOOLCHAIN_REFUSED = (FIXTURES / "toolchain-recovered.toml").read_text(encoding="utf-8")


def _write_toolchain(root, body: str = TOOLCHAIN_VALID) -> None:
    path = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def _packet(root, ident: str) -> str:
    return (root / ".factory" / "cycles" / "_standing" / "decisions"
            / f"{ident}.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- ORCH-112 ---


def test_ingest_packet_holds_the_report_in_the_designs_order(tmp_path):
    """The ingest frame's declared sections, in the design's order: the
    low-confidence area and the critical finding first, the recovered
    contract set, the measured baseline's parts (a ``none`` part naming the
    ``[commands]`` key), the toolchain lines, the review line — and none of
    the eight placeholder lines (ORCH-112)."""
    root = sup.make(tmp_path)
    run_id = _run(root)
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape\nLow confidence: the portal module")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": [
                    {"key": "SEC-1", "title": "the leak", "severity": "critical"},
                ]})
    _write_toolchain(root)
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = _packet(root, "spec")
    for line in _EIGHT:
        assert line not in packet, packet
    order = [
        "- Low confidence: the portal module",
        "- SEC-1: the leak",
        "- contracts:",
        "- tests:",
        "not measured: [commands] lint is not set",
        "- lint = uv run --no-project python tools/lint_check.py",
        # ORCH-686: the declared line of an empty review section says what
        # is true when no review pass stands (was the placeholder
        # "- the tool has not recomputed this review")
        "the recovered baseline has no review pass on record",
        "Set these before you approve: the baseline is taken again at the "
        "next survey of a cycle.",
        "vsdd config set commands.lint ",
        "## How to decide",
        "After approve: start work with /vsdd-factory:feature <what you want>.",
        SETTLE_SENTENCE.format(ident="spec"),
    ]
    at = -1
    for line in order:
        found = packet.find(line, at + 1)
        assert found > at, (line, packet)
        at = found
    assert packet.rstrip("\n").splitlines()[-1] == SETTLE_SENTENCE.format(ident="spec")


def test_ingest_packet_no_set_these_block_when_commands_are_set(tmp_path):
    """With the ``[commands]`` keys set the packet holds the modes and no
    `vsdd config set` line (ORCH-181), and no not-measured words."""
    root = sup.make(tmp_path)
    run_id = _run(root)
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    for key in ("test", "test_report", "lint", "format_check"):
        code, out, err = spp.vsdd(root, "config", "set", f"commands.{key}",
                                  "uv run --no-project python tools/x.py",
                                  tmp=tmp_path)
        assert code == 0, (out, err)
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = _packet(root, "spec")
    assert "vsdd config set commands." not in packet, packet
    assert "not measured: [commands] lint is not set" not in packet, packet
    assert "not measured: [commands] scan is not set" in packet, packet
    assert "- tests: none" in packet, packet  # a fresh record's parts, the take to come


def test_spec_plan_feature_packets_keep_their_sections(tmp_path):
    """A spec, a plan and a feature frame's packet keep every section their
    close fills, and print no placeholder of a section they do not
    (ORCH-112: the placeholders stand only where the frame declares the
    section)."""
    from vsdd.state.surveys import feature as feature_frame
    from vsdd.state.surveys import packet as packet_mod
    from vsdd.state.surveys import plan as plan_frame
    from vsdd.state.surveys import spec as spec_frame

    root = sup.make(tmp_path)
    open_it = packet_mod.open_unit_decision
    open_it(root, cycle="_standing", kind="spec", unit="", frame=spec_frame,
            detail={
                "summary": "the specification is ready to approve",
                "review": ["the tool has not recomputed this review"],
                "issues": ["one issue"],
                "recommended": ["one recommendation"],
                "toolchain": ["[commands] test = make"],
            })
    packet = _packet(root, "spec")
    assert "- one issue" in packet and "- one recommendation" in packet
    assert "[commands] test = make" in packet
    assert "- the tool has not recomputed this review" in packet
    for line in ("the decided step returned no decided",
                 "the estimate step returned no estimate",
                 "the ideas step returned no ideas",
                 "the assessment step returned no assessment"):
        assert line not in packet, (line, packet)

    open_it(root, cycle="_standing", kind="plan", unit="", frame=plan_frame,
            detail={
                "summary": "the plan is ready to approve",
                "review": ["the tool has not recomputed this review"],
                "estimate": {"agents": 12},
            })
    packet = _packet(root, "plan")
    assert "- agents: 12" in packet
    for line in ("the decided step returned no decided",
                 "the issues step returned no issues"):
        assert line not in packet, (line, packet)

    open_it(root, cycle="_standing", kind="spec", unit="", frame=feature_frame,
            detail={
                "summary": "the feature is ready",
                "issues": [], "recommended": [],
            })
    packet = _packet(root, "spec")
    # the feature's review section prints the verdict's line; the empty
    # issues and recommended sections print their declared strangers' line
    assert "the issues step returned no issues" not in packet
    assert "the toolchain step returned no toolchain" not in packet


def test_declared_section_without_data_prints_its_own_line(tmp_path):
    """A declared section whose data is absent prints the line the frame
    declared, in the part's own words — never 'the decided step returned no
    decided' (ORCH-112, ruling 2)."""
    root = sup.make(tmp_path)
    run_id = _run(root)
    # records that hold no marker: the rows produce nothing of their own,
    # so the section's declared line stands (5.1's own-words rule)
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape, no reservation")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = _packet(root, "spec")
    assert "no low-confidence area and no critical security finding is named" in packet
    for line in _EIGHT:
        assert line not in packet, (line, packet)


def _ingest_closed_packet(tmp_path, after_survey=None) -> str:
    """A real ingest closed on needs_human, its packet read back (the
    arrangement of test_survey_upkeep_stages's real-checkpoint test).
    ``after_survey(root, run_id)`` runs between the survey — whose baseline
    take precedes it — and the checkpoint."""
    from tests.unit import baseline_project
    from vsdd.gates import gate_ingest as gi
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    root = baseline_project.make(tmp_path)
    _write_toolchain(root)
    key = sup.spp.caller_key(root)
    code, out, err = sup.spp.vsdd(
        root, "survey", "ingest", "--guidance-uri", "packet", "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    run_id = json.loads(out)["run_id"]

    if after_survey is not None:
        after_survey(root, run_id)

    head = head_sha(root)
    analysis = root / ".factory" / "analysis" / "codebase" / "codebase.md"
    analysis.parent.mkdir(parents=True, exist_ok=True)
    for path in gi.coverage(root, head)["uncited"]:
        with analysis.open("a", encoding="utf-8") as handle:
            handle.write(f"Cites `{path}` on a line of its own.\n")
    measured = gi.measure(root, "ingest", run_id, wait=60)
    assert measured["ok"] is True and measured["passed"] is True, measured["failures"]

    store = steps_store.store_step

    def _store(name, method, agent, data, summary=""):
        store(root, {"step": {"run": run_id, "workflow": "ingest",
                              "name": name, "subject": "", "method": method,
                              "attempt": 1},
                     "status": "done", "summary": summary, "head": head,
                     "artifacts": [], "gates": [], "data": data},
              agent, head)

    _store("synthesis", "ingest-synthesis", "vsdd-factory:codebase-analyzer",
           {}, summary="the recovered shape\nLow confidence: the portal module")
    _store("security", "security-review", "vsdd-factory:security-reviewer",
           {"reviewed_sha": head, "findings": [{
               "key": "SEC-1", "title": "the leak", "severity": "critical",
               "category": "security", "scope": "unit",
           }], "claim_checks": [], "coverage": []})
    for pass_ in (1, 2):
        store(root, {"step": {"run": run_id, "workflow": "ingest",
                              "name": f"review-adversary-l1-p{pass_}",
                              "subject": "", "method": "review-specs",
                              "loop": 1, "pass": pass_, "attempt": 1},
                     "status": "done", "summary": "", "head": head,
                     "artifacts": [], "gates": [],
                     "data": {"reviewed_sha": head, "findings": [],
                              "claim_checks": [], "coverage": []}},
              "vsdd-factory:adversary", head)

    code, out, err = sup.spp.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    assert json.loads(out)["status"] == "needs_human"
    return _packet(root, "spec")


def test_ingest_packet_through_the_real_checkpoint_holds_the_order(tmp_path):
    """Through the real checkpoint (the arrangement of
    test_survey_upkeep_stages's): the packet's parts in the design's order
    and none of the eight placeholder lines."""
    packet = _ingest_closed_packet(tmp_path)
    for line in _EIGHT:
        assert line not in packet, (line, packet)
    at = -1
    for line in ("- Low confidence: the portal module",
                 "- SEC-1: the leak",
                 "- contracts:",
                 "Set these before you approve:",
                 "vsdd config set commands.",
                 "## How to decide"):
        found = packet.find(line, at + 1)
        assert found > at, (line, packet)
        at = found
    # ORCH-181: every `vsdd config set` line carries the recovered value of
    # its own key, unwrapped, and at least one such line is printed.
    lines = [line for line in packet.splitlines()
             if line.startswith("vsdd config set commands.")]
    assert lines, packet
    recovered = {
        "test": "uv run --no-project python -m pytest",
        "test_report": "junit:build/junit.xml",
        "lint": "uv run --no-project python tools/lint_check.py",
        "format_check": "uv run --no-project python tools/format_check.py",
    }
    for line in lines:
        argv = shlex.split(line)
        key = argv[3].split(".", 1)[1]
        assert argv[4] == recovered[key], line


def _contract(root, cid: str) -> None:
    """One recovered contract artifact, written and committed (the kind's
    own row in policy/artifacts.toml gives the id's shape)."""
    from .state_fixtures import spec_file

    spec_file(
        root,
        f".factory/specs/product/contracts/2.01/{cid}.md",
        f'---\nid: "{cid}"\ntitle: Contract\nstatus: draft\n'
        "subsystem: SS-01\ncapability: CAP-001\norigin: recovered\n---\n\n"
        "## Behavior\n\nIt holds.\n",
    )


def test_ingest_packet_names_the_recovered_contract_ids(tmp_path):
    """ORCH-112: the recovered contract set is the catalogue's, read where
    the packet is built — the count and the ids — not the survey-time
    baseline record, which the checkpoint's own row renews from the
    catalogue only after the close. Three contracts recovered on disk after
    the survey's take, and the packet names all three."""
    def _recover(root, _run_id):
        for cid in ("BC-1.01.001", "BC-1.01.002", "BC-1.01.003"):
            _contract(root, cid)

    packet = _ingest_closed_packet(tmp_path, _recover)
    assert "- contracts: 3: BC-1.01.001, BC-1.01.002, BC-1.01.003" in packet, packet


def test_the_contract_line_cuts_the_ids_at_eight(tmp_path):
    """ORCH-112: more than eight recovered contracts show the first eight
    and the count of what is left."""
    root = sup.make(tmp_path)
    _run(root)  # the live ingest run: the close detail's rows read it
    for number in range(1, 10):
        _contract(root, f"BC-2.01.{number:03d}")
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = _packet(root, "spec")
    ids = ", ".join(f"BC-2.01.{n:03d}" for n in range(1, 9))
    assert f"- contracts: 9: {ids} (1 more)" in packet, packet


# ---------------------------------------------------------------- ORCH-166 ---


def _blocked_step_record(root, run_id: str, *, name: str = "contracts",
                         method: str = "gather-contracts") -> None:
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "workflow": "spec", "subject": "",
                 "name": name, "method": method, "attempt": 1},
        "status": "blocked", "summary": "", "head": head, "artifacts": [],
        "gates": [], "data": {},
        "blocked": {"kind": "environment",
                    "reason": "no credential for the vendor portal is set"},
    }, "clerk", head)


def test_blocked_packet_holds_the_step_the_kind_and_the_whole_reason(tmp_path):
    """ORCH-166: the packet of a blocked decision holds the step's name and
    method, the kind and the whole reason, no placeholder section, the
    choices with their one line, no `skip` for a step that is not marked,
    and the who-settles sentence last."""
    root = sup.make(tmp_path)
    run_id = _run(root, "spec")
    _blocked_step_record(root, run_id)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(root, cycle="_standing", kind="blocked", unit="spec",
                       detail={
                           "id": "blocked.spec",
                           "reason": "environment",
                           "summary": "the spec cannot continue",
                           "detail": "step contracts: no credential",
                       }, run=run_id)
    packet = _packet(root, "blocked.spec")
    for line in _EIGHT:
        assert line not in packet, (line, packet)
    at = -1
    for line in (
        "- the blocked step is contracts (method gather-contracts)",
        "- the step's whole reason: no credential for the vendor portal is set",
        "- the kind is environment",
        "vsdd decide blocked.spec retry [-- note]",
        "  - runs the blocked step once more with your note as guidance and "
        "keeps every stage that is done",
        "vsdd decide blocked.spec direct -- <note>",
        "  - runs the unit once more with your note in every task of the run "
        "that follows",
        "vsdd decide blocked.spec descope",
        "  - takes the unit out of the cycle",
    ):
        found = packet.find(line, at + 1)
        assert found > at, (line, packet)
        at = found
    # skip is offered for no blocked decision of this base: no step carries
    # the marker, and the settle refusal says the packet's words.
    assert "vsdd decide blocked.spec skip" not in packet, packet
    assert packet.rstrip("\n").splitlines()[-1] == SETTLE_SENTENCE.format(
        ident="blocked.spec")


def test_blocked_packet_spike_limit_lists_open_spike_and_not_skip(tmp_path):
    """The packet of a blocked decision for spike_limit lists open-spike
    with its line of what it does, and no skip (ORCH-166, ORCH-206)."""
    root = sup.make(tmp_path)
    run_id = _run(root, "spec")
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "workflow": "spec", "subject": "",
                 "name": "port-assessment", "method": "assess-port",
                 "attempt": 1},
        "status": "blocked", "summary": "a spike is owed", "head": head,
        "artifacts": [], "gates": [], "data": {},
        "blocked": {"kind": "spike_limit", "reason": "a spike is owed"},
    }, "clerk", head)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(root, cycle="_standing", kind="blocked", unit="spec",
                       detail={
                           "id": "blocked.spec",
                           "reason": "spike_limit",
                           "summary": "a spike is owed",
                           "detail": "step port-assessment: a spike is owed",
                       }, run=run_id)
    packet = _packet(root, "blocked.spec")
    assert "vsdd decide blocked.spec open-spike name=<value>" in packet
    assert "  - writes a spike request; the unit waits until that spike is " \
        "closed" in packet, packet
    assert "vsdd decide blocked.spec skip" not in packet, packet
    assert "- the kind is spike_limit" in packet


def test_settle_skips_refusal_carries_the_packets_words(tmp_path):
    """settle_decision refuses `skip` with the words the packet would have
    used (ORCH-206)."""
    from vsdd.state import decisions as decisions_store
    from vsdd.state.store import DecisionRefused as DR

    root = sup.make(tmp_path)
    decisions_store.decision_open(root, cycle="_standing", kind="blocked",
                                  subject="spec", packet="# b\n",
                                  reason="environment")

    with pytest.raises(DR) as exc:
        decisions_store.settle_decision(root, "blocked.spec", "skip", {}, "", "")
    assert "the script may leave out" in str(exc.value)


# ------------------------------------------------- the refusal's sentence ---


def test_survey_refusal_ends_with_the_who_settles_sentence(tmp_path):
    """ORCH-166 ruling 4: the survey's refusal for a waiting decision ends
    with the sentence, through the real `vsdd survey spec`."""
    root = spp.make(tmp_path, brief=False)
    spp.approve_brief(root)
    from vsdd.state import decisions as decisions_store

    decisions_store.decision_open(root, cycle=spp.CYCLE, kind="blocked",
                                  subject="spec", packet="# b\n",
                                  reason="environment")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 1, (out, err)
    data = json.loads(out)
    error = data["error"] or ""
    assert error.startswith("spec waits on decision blocked.spec: "), error
    assert error.endswith(
        "A person settles this: type /vsdd-factory:decide blocked.spec "
        "<choice> in the session, or run vsdd decide blocked.spec <choice> "
        "in a terminal."), error


# ---------------------------------------------- ORCH-206, the note's ride ---


def test_retry_note_rides_as_config_guidance_once(tmp_path):
    """ORCH-206: after `retry -- <note>` the next survey answers
    config.guidance with the note, config.revise stays {} and every stage
    that is done stays done; a later close of the unit ends the note; a
    caller's own --guidance wins where both stand."""
    root = spp.make(tmp_path, brief=False)
    spp.approve_brief(root)
    from vsdd.state import decisions as decisions_store

    decisions_store.decision_open(root, cycle=spp.CYCLE, kind="blocked",
                                  subject="spec", packet="# b\n",
                                  reason="environment")
    # settled the way the hook runner settles it, through the store: the
    # decide command itself is person-only and refuses an agent's call
    decisions_store.settle_decision(root, "blocked.spec", "retry", {},
                                    "the person's note for the step", "sess-ps")
    key = spp.caller_key(root)

    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    config = json.loads(out)["config"]
    assert config["guidance"] == "the person's note for the step", config
    assert config["revise"] == {}, config

    # the caller's own guidance wins where both stand
    from vsdd.state.cycles import closure_update

    note = spp.encode("the caller's own guidance")
    code, out, err = spp.vsdd(root, "survey", "spec", "--guidance-uri", note,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["config"]["guidance"] == "the caller's own guidance"

    # a later close of the unit — a stage entry stamped after the
    # settlement — ends the note
    def _stamp(record: dict) -> None:
        record["stages"] = dict(record.get("stages") or {})
        record["stages"]["checks"] = {"state": "done", "sha": "", "artifacts": [],
                                      "at": "9999-01-01T00:00:00Z"}

    closure_update(root, spp.CYCLE, "spec", "", _stamp)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["config"]["guidance"] == "", json.loads(out)["config"]


# --------------------------------------------------------- ORCH-181, part 2 ---


def test_commands_unset_names_the_recovered_lines(tmp_path):
    """status's commands_unset names every unset key a recovered line
    exists for; the file's plan is pending here, so the keys it supplies
    are the next survey's to write (ORCH-357) and the fix says so instead
    of printing `vsdd config set` commands for them (ORCH-464). Before the
    pending plan's own clause, on the same fixture, the fix was the
    `run:` commands of every recovered line (measured on 2cb3b3eb and
    pinned here until then)."""
    root = _mounted(tmp_path)
    _write_toolchain(root)
    from .state_fixtures import approve_spec, open_cycle

    open_cycle(root)
    approve_spec(root)
    from vsdd.state.status_checks import checks

    config = {"locks": [], "spikes": []}
    found = [p for p in checks(root, config, None) if p["code"] == "commands_unset"]
    assert found, "no commands_unset problem"
    text, fix = found[0]["text"], found[0]["fix"]
    assert text == ("[commands] has no test and test_report and lint and "
                    "format_check (the approved toolchain file supplies them)")
    # ORCH-358: the fixture's [commands] hold the pair (test and test_report
    # together, the report in its junit: form), so the file supplies every
    # missing key and no placeholder stands.
    assert fix == (
        "the approved toolchain file fills test and test_report and lint "
        "and format_check at the next survey: nothing to type; "
        "a gate with no command still never reads as a pass"
    )


def test_commands_unset_keeps_placeholders_beside_recovered_lines(tmp_path):
    """r3-C1-2: the whole fix is the mixed form — the placeholder's words
    for a key with no recovered line stand beside the pending plan's own
    clause for the keys the file supplies, however many lines are
    recovered (ORCH-464: the plan is pending, so the survey writes them
    and no `run:` commands are printed for them — before the pending
    plan's own clause, on the same fixture, the `run:` lines of the
    recovered keys stood here, measured on 2cb3b3eb)."""
    root = _mounted(tmp_path)
    _write_toolchain(
        root, (FIXTURES / "toolchain-r3-mixed.toml").read_text(encoding="utf-8")
    )
    from .state_fixtures import approve_spec, open_cycle

    open_cycle(root)
    approve_spec(root)
    from vsdd.state.status_checks import checks

    config = {"locks": [], "spikes": []}
    found = [p for p in checks(root, config, None) if p["code"] == "commands_unset"]
    assert found, "no commands_unset problem"
    assert found[0]["text"] == ("[commands] has no test and test_report "
                                "(the approved toolchain file supplies lint "
                                "and format_check)")
    assert found[0]["fix"] == (
        "add test = <the project's test command> and test_report = <the "
        "project's test_report command> under [commands] in "
        ".factory/factory.toml; "
        "the approved toolchain file fills lint and format_check at the "
        "next survey: nothing to type; "
        "a gate with no command still never reads as a pass"
    )


def test_commands_unset_placeholder_where_no_line_is_recovered(tmp_path):
    """A key with no recovered line keeps the placeholder's own words, joined
    by `and` under the `[commands]` name as before the round (ORCH-181), and
    the commands of a toolchain file the apply would refuse print nowhere."""
    root = _mounted(tmp_path)
    from .state_fixtures import approve_spec, open_cycle

    open_cycle(root)
    approve_spec(root)
    from vsdd.state.status_checks import checks

    config = {"locks": [], "spikes": []}
    found = [p for p in checks(root, config, None) if p["code"] == "commands_unset"]
    assert found, "no commands_unset problem"
    assert found[0]["text"] == "[commands] has no test and test_report"
    assert found[0]["fix"] == (
        "add test = <the project's test command> and test_report = <the "
        "project's test_report command> under [commands] in "
        ".factory/factory.toml; a gate with no command still never reads "
        "as a pass"
    )
    assert "vsdd config set" not in found[0]["fix"]
    assert "commands_unset" in found[0]["code"]


def test_commands_unset_refused_file_prints_no_supply_clause(tmp_path):
    """A toolchain file the apply refuses is applied by no survey, so the
    problem's words and placeholders stand as before ORCH-464 and no
    supplies clause is printed; the refusal itself is toolchain_problem's
    (ORCH-199)."""
    root = _mounted(tmp_path)
    _write_toolchain(root, TOOLCHAIN_REFUSED)
    from .state_fixtures import approve_spec, open_cycle

    open_cycle(root)
    approve_spec(root)
    from vsdd.state.status_checks import checks

    config = {"locks": [], "spikes": []}
    found = [p for p in checks(root, config, None) if p["code"] == "commands_unset"]
    assert found, "no commands_unset problem"
    assert found[0]["text"] == "[commands] has no test and test_report"
    assert found[0]["fix"] == (
        "add test = <the project's test command> and test_report = <the "
        "project's test_report command> under [commands] in "
        ".factory/factory.toml; a gate with no command still never reads "
        "as a pass"
    )
    assert "nothing to type" not in found[0]["fix"]


def test_commands_unset_prints_run_clause_when_the_plan_is_refused(tmp_path):
    """co-final-product-7-C1-3: the ``run:`` clause of the recovered lines
    stands where the plan is not pending and supplies nothing — a file
    whose shape the apply takes (``recovered_commands`` answers ``ok``)
    and whose plan the apply refuses: the file names a ``[[repo]]`` entry
    and this project is not a hub. No placeholder stands (every missing
    key is recovered) and no supplies clause (nothing is pending); measured
    on be9b305e3, 2026-12-05."""
    root = _mounted(tmp_path)
    _write_toolchain(
        root,
        "[commands]\n"
        "test = \"uv run --no-project python -m pytest\"\n"
        "test_report = \"junit:build/junit.xml\"\n"
        "\n[[repo]]\nname = \"member\"\n",
    )
    from .state_fixtures import approve_spec, open_cycle

    open_cycle(root)
    approve_spec(root)
    from vsdd.state.status_checks import checks

    config = {"locks": [], "spikes": []}
    found = [p for p in checks(root, config, None) if p["code"] == "commands_unset"]
    assert found, "no commands_unset problem"
    assert found[0]["text"] == "[commands] has no test and test_report"
    assert found[0]["fix"] == (
        "run: vsdd config set commands.test 'uv run --no-project python -m "
        "pytest'; vsdd config set commands.test_report "
        "junit:build/junit.xml; a gate with no command still never reads as "
        "a pass"
    )


# --------------------------------------------------------- ORCH-199 ------


def test_toolchain_refused_at_the_write_and_by_validate(tmp_path):
    """ORCH-199: the write rule and `vsdd validate` refuse a toolchain file
    the apply would refuse, by the apply's own check, the refusal naming
    the key and the keys that exist."""
    root = sup.make(tmp_path)
    _write_toolchain(root, TOOLCHAIN_REFUSED)
    from vsdd.state.artifacts import check_paths

    rel = ".factory/specs/architecture/toolchain.toml"
    problems = check_paths(root, [rel], config=None, references=False)
    codes = [p.code for p in problems]
    assert "toolchain_refused" in codes, [p.__dict__ for p in problems]
    problem = next(p for p in problems if p.code == "toolchain_refused")
    assert "junit_report" in problem.message
    assert "tests, harness, ci, repo_config, manifests, docs, source" in problem.message
    assert "refused whole" in problem.message
    # a corrected file raises nothing (ORCH-358's whole greenfield file: the
    # pair whole, the report in its junit: form, the classes as globs)
    corrected = (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
    (root / rel).write_text(corrected, encoding="utf-8")
    problems = check_paths(root, [rel], config=None, references=False)
    assert all(p.code != "toolchain_refused" for p in problems)


def test_status_names_the_refused_toolchain(tmp_path):
    """ORCH-199: a refused apply is a problem of status, with the reason,
    the file and the valid lines as hand-set commands."""
    root = _mounted(tmp_path)
    _write_toolchain(root, TOOLCHAIN_REFUSED)
    from vsdd.state.status_checks import checks

    found = [p for p in checks(root, {"locks": [], "spikes": []}, None)
             if p["code"] == "toolchain_refused"]
    assert found, "no toolchain_refused problem"
    assert "junit_report" in found[0]["text"]
    assert ".factory/specs/architecture/toolchain.toml" in found[0]["text"]
    assert "vsdd config set commands.test_report" in found[0]["fix"]


def test_quoting_survives_a_posix_shell(tmp_path):
    """A recovered line holding a double quote or a dollar sign is printed
    so a shell takes it whole (ORCH-181): the argv `shlex.split` returns
    carries the value unchanged, as sh, bash and dash read it."""
    from vsdd.state.toolchain import command_lines

    lines = command_lines([
        ("test", 'uv run --no-project python tools/x.py --flag "a b" --$HOME'),
        ("lint", "echo it's fine"),
    ])
    argv = shlex.split(lines[0])
    assert argv[:4] == ["vsdd", "config", "set", "commands.test"], argv
    assert argv[4] == 'uv run --no-project python tools/x.py --flag "a b" --$HOME'
    argv = shlex.split(lines[1])
    assert argv[3] == "commands.lint" and argv[4] == "echo it's fine"


def test_reader_prints_nothing_for_an_unparsable_file(tmp_path):
    """A toolchain file that is absent or does not parse prints nothing and
    is no fault of the close (ORCH-181)."""
    from vsdd.state.toolchain import recovered_commands

    root = sup.make(tmp_path)
    answer = recovered_commands(root)
    assert answer["state"] == "absent" and answer["commands"] == []
    _write_toolchain(root, "not toml at all [[[")
    answer = recovered_commands(root)
    assert answer["state"] != "ok" and answer["commands"] == []
    _write_toolchain(root, "[commands]\nlint = 'echo hi'\n")
    answer = recovered_commands(root)
    assert answer["state"] == "ok"
    assert answer["commands"] == [("lint", "echo hi")]


def test_refused_file_never_prints_a_line_to_set(tmp_path):
    """ORCH-199 ruling 4c: a line the apply would refuse is never printed
    as a line to set — the reader answers nothing for a refused file, and
    the packet's recovery block stays empty."""
    root = sup.make(tmp_path)
    _write_toolchain(root, TOOLCHAIN_REFUSED)
    from vsdd.state.toolchain import recovered_commands

    answer = recovered_commands(root)
    assert answer["state"] == "refused" and answer["commands"] == []
    assert answer["valid"], answer  # the hand remedy keeps the valid lines
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    _run(root)
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = _packet(root, "spec")
    assert "vsdd config set commands." not in packet, packet
    assert "Set these before you approve" not in packet, packet


def test_the_summary_cut_lands_on_a_word(tmp_path):
    """ORCH-166: a headline over the cap is cut at a word — never in the
    middle of one."""
    root = sup.make(tmp_path)
    _run(root)
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    long_summary = "x" * 155 + " SENTINELWORD the rest of the headline"
    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": long_summary}, frame=ingest_frame)
    packet = _packet(root, "spec")
    # the cut leaves the whole last word off, so the line is the x-run and
    # the ellipsis alone: never "x… SENTINELFOO", never a mid-word fragment
    assert packet.split("\n")[2] == "x" * 155 + "…", packet.split("\n")[2]


# ---------------------------------------- ORCH-166, through the checkpoint ---


def _spec_blocked(tmp_path, records) -> str:
    """A real spec checkpoint whose run carries ``records`` (step dicts
    without the run and head filled), its blocked packet read back — the
    arrangement of test_survey_plan_close.py::test_t20_blocked_kinds_and_stuck_count."""
    root = spp.make(tmp_path, brief=False)
    spp.approve_brief(root)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    for name, method, status, summary, kind, reason in records:
        record = {"step": {"run": run_id, "name": name, "workflow": "spec",
                           "subject": "", "attempt": 1, "method": method},
                  "status": status, "summary": summary, "head": head,
                  "artifacts": [], "gates": [], "data": {}}
        if kind:
            record["blocked"] = {"kind": kind, "reason": reason}
        steps_store.store_step(root, record, "clerk", head)
    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    return (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
            / "blocked.spec.md").read_text(encoding="utf-8")


def test_the_blocked_step_is_the_step_the_assessor_chose(tmp_path):
    """ORCH-166: through a frame's real checkpoint, the packet's blocked
    step is the record the decision was opened from — the first final
    record of a kind an agent set, read once — not the run's first blocked
    record of any kind."""
    packet = _spec_blocked(tmp_path, [
        ("architecture", "draft-architecture", "blocked",
         "the architecture stencil waits", "other",
         "the architecture stencil waits for the module table"),
        ("contracts", "gather-contracts", "blocked",
         "no credential is set", "environment",
         "no credential for the vendor portal is set"),
    ])
    assert "- the blocked step is contracts (method gather-contracts)" in packet, packet
    assert "- the step's whole reason: no credential for the vendor portal " \
        "is set" in packet, packet
    assert "- the kind is environment" in packet, packet
    assert "draft-architecture" not in packet, packet
    # fix-packet-sections-r2-C1-1: the reason prints once — the rows see the
    # detail without its "detail" key, so the waiting merge's "the delivery
    # said" label repeats nothing here.
    assert "the delivery said" not in packet, packet
    assert packet.count("no credential for the vendor portal is set") == 1, packet


def test_the_blocked_step_of_a_spike_limit_carries_the_method(tmp_path):
    """ORCH-166: through a frame's real checkpoint, a spike_limit decision
    opened from a needs_spike record names the step and its method, the
    record the row chose itself, and the kind."""
    packet = _spec_blocked(tmp_path, [
        ("port-assessment", "assess-port", "needs_spike", "a spike is owed",
         "", ""),
    ])
    assert "- the blocked step is port-assessment (method assess-port)" in packet, packet
    assert "- the step's whole reason: a spike is owed" in packet, packet
    assert "- the kind is spike_limit" in packet, packet


def test_the_whole_reason_stands_cut_at_no_less_than_the_cap(tmp_path):
    """ORCH-166: the packet holds the whole reason — 500 characters here,
    inside the 600 the packet allows — not a 160-character cut of it."""
    reason = ("the vendor portal rejects every signed request after the "
              "credential rotation, and the retry the clerk tried wrote "
              "over the staging token, so the step cannot gather the "
              "contracts until the person rotates the token again")
    reason = (reason + " " + reason)[:500]
    root = sup.make(tmp_path)
    run_id = _run(root, "spec")
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "workflow": "spec", "subject": "",
                 "name": "contracts", "method": "gather-contracts",
                 "attempt": 1},
        "status": "blocked", "summary": "", "head": head, "artifacts": [],
        "gates": [], "data": {},
        "blocked": {"kind": "environment", "reason": reason},
    }, "clerk", head)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(root, cycle="_standing", kind="blocked", unit="spec",
                       detail={
                           "id": "blocked.spec",
                           "reason": "environment",
                           "summary": "the spec cannot continue",
                           "detail": f"step contracts: {reason}",
                       }, run=run_id)
    packet = _packet(root, "blocked.spec")
    assert f"- the step's whole reason: {reason}" in packet, packet


# ------------------------------------------- ORCH-206, the direct and the end ---


def test_direct_writes_the_frame_again_with_the_note(tmp_path):
    """ORCH-206: the packet's direct line is true through the real store
    settlement and the real survey — config.revise carries the note under
    the review stage and no stage of the frame stays done."""
    root = spp.make(tmp_path, brief=False)
    spp.approve_brief(root)
    from vsdd.state import decisions as decisions_store

    decisions_store.decision_open(root, cycle=spp.CYCLE, kind="blocked",
                                  subject="spec", packet="# b\n",
                                  reason="environment")
    decisions_store.settle_decision(root, "blocked.spec", "direct", {},
                                    "the person's direct note", "sess-ps")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    data = json.loads(out)
    assert data["config"]["revise"] == {"stage": "review",
                                        "note": "the person's direct note"}, data
    assert data["done"] == [], data


def test_a_newer_settled_decision_ends_the_retry_note(tmp_path):
    """ORCH-206: the note of a settled retry rides once — a decision of the
    unit's settled after it ends it, and the next survey answers
    config.guidance empty."""
    root = spp.make(tmp_path, brief=False)
    spp.approve_brief(root)
    from vsdd.state import decisions as decisions_store

    decisions_store.decision_open(root, cycle=spp.CYCLE, kind="blocked",
                                  subject="spec", packet="# b\n",
                                  reason="environment")
    decisions_store.settle_decision(root, "blocked.spec", "retry", {},
                                    "the person's note for the step",
                                    "sess-ps",
                                    now="2026-01-01T00:00:01Z")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["config"]["guidance"] == "the person's note for the step"

    # a newer settled decision of the unit's — a direct on a finding — ends
    # the note; the blocked record itself stays settled
    decisions_store.decision_open(root, cycle=spp.CYCLE, kind="finding",
                                  subject="spec", packet="# f\n")
    decisions_store.settle_decision(root, "finding.spec", "direct", {},
                                    "the person's direct", "sess-ps",
                                    now="2026-01-01T00:00:02Z")
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["config"]["guidance"] == "", json.loads(out)["config"]


# ----------------------------------------------------- ORCH-199, the status ----


def test_status_names_the_refused_toolchain_path_once(tmp_path):
    """ORCH-199: the problem names the file's own path — TOOLCHAIN_REL, not
    a .factory/ prefix added to it twice — and its remedy is one
    `vsdd config set` command per valid line, parted by `; `."""
    root = _mounted(tmp_path)
    _write_toolchain(root, TOOLCHAIN_REFUSED)
    from vsdd.state.status_checks import checks

    found = [p for p in checks(root, {"locks": [], "spikes": []}, None)
             if p["code"] == "toolchain_refused"]
    assert found, "no toolchain_refused problem"
    problem = found[0]
    assert problem["text"].count(".factory/specs/architecture/toolchain.toml") == 1
    assert ".factory/.factory" not in problem["text"]
    assert ".factory/.factory" not in problem["fix"]
    hand = problem["fix"].split("by hand: ", 1)[1]
    commands = hand.split("; ")
    assert len(commands) == 3, problem["fix"]
    import shlex

    values = {
        "test_report": "uv run --no-project python tools/junit_runner.py",
        "lint": "uv run --no-project python tools/lint_check.py",
        "format_check": "uv run --no-project python tools/format_check.py",
    }
    for command in commands:
        assert command.startswith("vsdd config set commands."), command
        argv = shlex.split(command)
        key = argv[3].split(".", 1)[1]
        assert key in values, command
        assert argv[4] == values[key], command


# -------------------------------------- ORCH-284, the rows a packet asks again ---


def test_the_blocked_packet_asks_the_packet_rows(tmp_path):
    """ORCH-284: a blocked decision's packet asks the rows of every section,
    after the step's lines — the adoption line of a blocked story is another
    unit's wiring and comes back, once."""
    root = sup.make(tmp_path)
    run_id = _run(root, "spec")
    _blocked_step_record(root, run_id)
    from vsdd.state.cycles import closure_update

    def mutate(record):
        record["adoption"] = {
            "kind": "conflict",
            "detail": "story S-9.01: up/x at abcdef123456 is not this clone's",
        }

    closure_update(root, "_standing", "story", "S-9.01", mutate)
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="blocked", unit="S-9.01",
        detail={"id": "blocked.S-9.01", "reason": "environment",
                "summary": "the story cannot continue",
                "detail": "step contracts: the portal refuses the requests"},
        run=run_id)
    packet = _packet(root, "blocked.S-9.01")
    assert "- the blocked step is contracts (method gather-contracts)" in packet, packet
    adoption = "Adoption: story S-9.01: up/x at abcdef123456 is not this clone's"
    assert adoption in packet, packet
    assert packet.count(adoption) == 1, packet


def test_a_row_after_an_undeclared_section_is_still_asked(tmp_path):
    """ORCH-284: the rows of the sections the frame does not declare are
    still asked, in the nine's order, before the review section the frame
    declares — and no 'returned no' placeholder stands for an undeclared
    section."""
    root = sup.make(tmp_path)
    from vsdd.state import surveys as surveys_pkg
    from vsdd.state.surveys import feature as feature_frame
    from vsdd.state.surveys.packet import open_unit_decision
    from vsdd.state.surveys.row_conflict import Row

    row = Row("packet", "toolchain", "probe_row",
              lambda root, cycle, detail: ["- the probe row stood"])
    surveys_pkg.tables()  # the one lazy load first: it refills _ROWS, so an
    # append made before it is wiped (the load runs once a process)
    surveys_pkg._ROWS.append(row)
    try:
        open_unit_decision(
            root, cycle="_standing", kind="spec", unit="",
            detail={"summary": "the feature is ready", "issues": [],
                    "recommended": []},
            frame=feature_frame)
    finally:
        surveys_pkg._ROWS.remove(row)
    packet = _packet(root, "spec")
    assert "- the probe row stood" in packet, packet
    assert "- the probe row stood" in packet.split(
        "no open finding stands against the feature")[0], packet
    # no placeholder for a section no packet prints its own lines for
    assert "the toolchain step returned no toolchain" not in packet, packet
    # the declared section that fills nothing keeps its own line
    assert "the run raised no feasibility issue" in packet, packet


# ----------------------------------------------- P3SEAM-01, the change analysis ---


def test_the_feature_spec_packet_names_the_change_analysis(tmp_path, monkeypatch):
    """P3SEAM-01: through the real feature checkpoint, the packet of the
    feature cycle's spec decision names the stored change analysis — the
    route, the specification files it names, and the why line built from
    the keys the store keeps (the intent, the severity, the files
    estimate). The delta is stored by the real command (`vsdd feature route
    --delta-file`), the decision opened by the real checkpoint."""
    from tests.unit import gate_plan_project as gp
    from vsdd.state import gate_evidence

    root = spp.make(tmp_path, brief=False, with_cycle=False)
    spp.release_baseline(root)
    from .state_fixtures import spec_file

    spec_file(root, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
    spec_file(root, gp.DOMAIN_REL, gp.DOMAIN)
    spec_file(root, gp.CONTRACT_REL, gp.CONTRACT_MD)
    # ten stored contracts, two changed and eight added: the ids line of
    # the packet is cut at eight with the count of the rest (r3-C1-2)
    second = gp.CONTRACT_MD.replace(gp.CONTRACT, "BC-1.01.002")
    spec_file(root, gp.CONTRACT_REL.replace(gp.CONTRACT, "BC-1.01.002"), second)
    delta_path = tmp_path / "delta.json"
    delta_path.write_text(json.dumps({
        "intent": "feature", "severity": "high",
        "contracts_changed": [gp.CONTRACT, "BC-1.01.002"],
        "contracts_added": [f"BC-1.01.{n:03d}" for n in range(3, 11)],
        "modules": ["app"], "critical_modules": [], "ui": False,
        "cross_repo": [], "files_estimate": 3,
    }), encoding="utf-8")
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "feature", "--request-uri",
                              spp.encode("Add median to tally.stats"), "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    run_id, cycle = answer["run_id"], answer["cycle"]
    code, out, err = spp.vsdd(root, "feature", "route", "--run", run_id,
                              "--delta-file", str(delta_path), "--json",
                              key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    assert json.loads(out)["route"] == "standard", json.loads(out)

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)

    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    # the review pass accounts for the live specification scope, as a real
    # specification loop's reviewer record does
    live = gate_spec.items(root, "spec", "") or []
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]
    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": "feature", "subject": "",
                 "method": "review-specs", "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                 "coverage": coverage}},
        "vsdd-factory:adversary", head)
    code, out, err = spp.vsdd(root, "checkpoint", "feature", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    data = json.loads(out)
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / cycle / "decisions" / "spec.md") \
        .read_text(encoding="utf-8")
    assert "- the change analysis names the standard route" in packet, packet
    # ten stored contracts: the ids line carries the whole cut, eight and
    # the count of the rest, as the contract ids are cut (r3-C1-2)
    assert (
        "- the analysis names: BC-1.01.001, BC-1.01.002, BC-1.01.003, "
        "BC-1.01.004, BC-1.01.005, BC-1.01.006, BC-1.01.007, BC-1.01.008 "
        "(2 more)"
    ) in packet, packet
    assert "- why: intent feature, severity high, 3 files estimated" in packet, packet


def test_a_feature_cycle_with_no_stored_analysis_prints_the_declared_line(tmp_path):
    """P3SEAM-01: a cycle that stores no analysis keeps the frame's declared
    line, in the part's own words."""
    root = sup.make(tmp_path)
    from vsdd.state.surveys import feature as feature_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the feature is ready", "issues": [],
                "recommended": []},
        frame=feature_frame)
    packet = _packet(root, "spec")
    assert ("no change analysis is stored in the cycle's feature closure: "
            "a trivial or bug-fix route closes with no spec decision") in packet, packet


# ------------------------------------------------- fix-packet-sections-C1-1 ---


def test_the_spec_frame_names_the_planned_toolchain_line(tmp_path):
    """C1-1: the spec frame's declared toolchain line stands, word for word,
    where the close detail carries no toolchain data."""
    root = sup.make(tmp_path)
    from vsdd.state.surveys import spec as spec_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(root, cycle="_standing", kind="spec", unit="",
                       detail={"summary": "the specification is ready"},
                       frame=spec_frame)
    packet = _packet(root, "spec")
    assert ("no toolchain line is planned yet: the approved toolchain file "
            "fills the unset [commands] keys at the next survey") in packet, packet


def test_the_ingest_packet_names_the_refused_toolchain(tmp_path):
    """C1-1: a toolchain file the apply would refuse names the refusal in
    the ingest's packet, and no 'holds no command' line prints for it."""
    root = sup.make(tmp_path)
    run_id = _run(root)
    _write_toolchain(root, TOOLCHAIN_REFUSED)
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    from vsdd.gates.baseline import create

    create(root, "ingest", head=sup.sb.head_of(root))
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = _packet(root, "spec")
    # ORCH-449 with ORCH-358: the helper builds the sentence, this frame's
    # own noun in it, and names the file
    assert ("- the recovered toolchain would be refused at its application: "
            ".factory/specs/architecture/toolchain.toml: "
            "[paths].junit_report is not a key") in packet, packet
    assert "holds no command the configuration lacks" not in packet, packet


# --------------------------------------------------- ORCH-358, pair and forms ---


def test_the_pair_and_the_report_form_are_refused(tmp_path):
    """ORCH-358: `test` and `test_report` stand together or not at all, and a
    `*_report` value holds its report's form — a file with one of the pair
    alone is answered with the pair's sentence naming the missing key
    (r3-C2-3: the pair is no whole-file refusal, the sentence carries the
    minimum's own words), a command under a report key is refused with the
    report-key sentence, and a whole file is taken. The pair is the empty
    repository's ask (ORCH-450): the project driven here is the plain
    initialised one, and the pair's sentence comes from the green minimum,
    the shape's refusals from the one check."""
    root = _mounted(tmp_path)
    rel = ".factory/specs/architecture/toolchain.toml"
    from vsdd.state.artifacts import check_paths
    from vsdd.state.toolchain import green_minimum_refusal

    _write_toolchain(root, '[commands]\ntest = "pytest"\n')
    message = green_minimum_refusal(root)
    assert "[commands].test_report is missing" in message, message
    assert "test and test_report stand together or not at all" in message, message
    assert "does not converge without them" in message, message
    assert "refused whole" not in message, message
    _write_toolchain(root, '[commands]\ntest_report = "junit:build/junit.xml"\n')
    message = green_minimum_refusal(root)
    assert "[commands].test is missing" in message, message
    assert "test and test_report stand together or not at all" in message, message
    _write_toolchain(
        root,
        '[commands]\ntest = "pytest"\ntest_report = "python -m pytest --tb=short"\n',
    )
    problems = check_paths(root, [rel], config=None, references=False)
    message = next(p.message for p in problems if p.code == "toolchain_refused")
    assert (
        "a report key holds where the report is written, not the command: "
        "put the command under `test`"
    ) in message, message
    _write_toolchain(
        root,
        '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n'
        'lint_report = "python -m pylint"\n',
    )
    problems = check_paths(root, [rel], config=None, references=False)
    message = next(p.message for p in problems if p.code == "toolchain_refused")
    assert "must be sarif:<path>" in message, message
    assert "put the command under `lint`" in message, message
    # a whole file is taken
    _write_toolchain(
        root, (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
    )
    problems = check_paths(root, [rel], config=None, references=False)
    assert all(p.code == "unreadable" or not p.message for p in problems) or all(
        p.code != "toolchain_refused" for p in problems
    ), problems


def test_the_report_path_fault_has_its_own_sentence(tmp_path):
    """ORCH-358: a value in the report's form whose path is not relative
    inside the worktree — absolute, climbing with .., or empty — is refused
    with the path's own sentence, the value named, and not with the command
    sentence a value without the prefix draws."""
    root = sup.make(tmp_path)
    rel = ".factory/specs/architecture/toolchain.toml"
    from vsdd.state.artifacts import check_paths

    for value in ("junit:/abs.xml", "junit:build/../j.xml", "junit:"):
        _write_toolchain(root, f'[commands]\ntest = "p"\ntest_report = "{value}"\n')
        problems = check_paths(root, [rel], config=None, references=False)
        message = next(p.message for p in problems if p.code == "toolchain_refused")
        assert (
            f"[commands].test_report holds {value}: the report's path must "
            "be relative inside the worktree"
        ) in message, (value, message)
        assert "refused whole" in message, message
        assert "not the command" not in message, message


def test_the_legs_toolchain_file_is_refused_naming_its_faults(tmp_path):
    """ORCH-358: the real greenfield leg's file is refused at the write,
    naming the invented [paths] key it carries — the walk's first fault — and
    the real `vsdd validate` says the same."""
    root = sup.make(tmp_path)
    rel = ".factory/specs/architecture/toolchain.toml"
    _write_toolchain(
        root, (FIXTURES / "toolchain-r3-green-leg.toml").read_text(encoding="utf-8")
    )
    from vsdd.state.artifacts import check_paths

    problems = check_paths(root, [rel], config=None, references=False)
    message = next(p.message for p in problems if p.code == "toolchain_refused")
    assert "[paths].package is not a key" in message, message
    assert "refused whole" in message, message
    key = sup.spp.caller_key(root)
    code, out, err = sup.spp.vsdd(root, "validate", rel, "--json", key=key, tmp=tmp_path)
    assert code == 1, (out, err)
    codes = [p["code"] for p in json.loads(out)["problems"]]
    assert "toolchain_refused" in codes, out


# ------------------------------------------------ ORCH-374, the green minimum ---


def test_the_green_minimum_of_an_empty_repository(tmp_path):
    """ORCH-374, part 4: a file that stands in a project with no baseline and
    no test command is weighed against what an empty repository needs —
    commands alone supply less, the whole file does not — a [paths].tests
    glob that is a bare directory's name is refused by its own sentence, and
    a project with a baseline is not asked."""
    root = _mounted(tmp_path)
    rel = ".factory/specs/architecture/toolchain.toml"
    _write_toolchain(root, TOOLCHAIN_VALID)
    from vsdd.state.artifacts import check_paths
    from vsdd.state.toolchain import green_minimum_refusal

    message = green_minimum_refusal(root)
    assert "[paths].tests" in message, message
    assert "supplies less than an empty repository needs" in message, message
    whole = (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
    _write_toolchain(
        root,
        '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n'
        '[paths]\ntests = ["tests"]\n',
    )
    problems = check_paths(root, [rel], config=None, references=False)
    message = next(p.message for p in problems if p.code == "toolchain_refused")
    assert "** takes everything below a directory" in message, message
    _write_toolchain(
        root, whole
    )
    assert green_minimum_refusal(root) == ""
    problems = check_paths(root, [rel], config=None, references=False)
    assert all(p.code != "toolchain_green_refused" for p in problems), problems
    # a test command standing in factory.toml: the scoping's other exit
    root_b = sup.make(tmp_path / "b")
    _write_toolchain(root_b, TOOLCHAIN_VALID)
    assert green_minimum_refusal(root_b) == ""


def test_the_green_minimum_is_not_asked_of_a_baseline(tmp_path):
    """ORCH-374: a project with a release baseline and no test command in
    factory.toml is not asked what an empty repository's file must hold —
    the scoping's baseline line, not the project's commands, excuses it."""
    from .survey_plan_project import release_baseline
    from vsdd.state.toolchain import _green_scoping, green_minimum_refusal

    root = spp.make(tmp_path)
    _write_toolchain(root, '[commands]\ntest = "pytest"\n')
    assert _green_scoping(root) is True
    release_baseline(root)
    assert _green_scoping(root) is False
    assert green_minimum_refusal(root) == ""


def test_the_minimum_is_not_asked_of_a_cycle_on_a_baseline(tmp_path):
    """ORCH-483: an open cycle whose record stores a baseline is no empty
    repository — the scoping reads the cycle's stored baseline the way the
    feature frame reads it, one home, and neither the minimum nor the
    close's absent-file hold asks an ingested feature cycle the three
    keys."""
    from .state_fixtures import open_cycle
    from vsdd.state.cycles import cycle_write, cycles_open
    from vsdd.state.toolchain import (
        _green_scoping,
        green_minimum_absent_refusal,
        green_minimum_refusal,
    )

    root = _mounted(tmp_path)
    open_cycle(root)
    record = cycles_open(root)[0]
    cycle_write(root, dict(record, baseline="ingest"))
    _write_toolchain(root, '[commands]\ntest = "pytest"\n')
    assert _green_scoping(root) is False
    assert green_minimum_refusal(root) == ""
    assert green_minimum_absent_refusal(root) == ""


def test_an_ingest_in_progress_is_not_asked_the_minimum(tmp_path):
    """ORCH-483: a standing ingest in progress — its standing closure standing
    and not closed — is no empty repository: the scoping answers False, and
    validate and status say nothing of the minimum and the close is not
    held."""
    from vsdd.gates.gate_spec import _s_valid
    from vsdd.state.cycles import closure_update
    from vsdd.state.status_checks import checks
    from vsdd.state.toolchain import (
        TOOLCHAIN_REL,
        _green_scoping,
        green_minimum_absent_refusal,
        green_minimum_refusal,
    )

    root = _mounted(tmp_path)
    closure_update(root, "_standing", "ingest", "", lambda record: None)
    _write_toolchain(root, '[commands]\ntest = "pytest"\n')
    assert _green_scoping(root) is False
    assert green_minimum_refusal(root) == ""
    assert green_minimum_absent_refusal(root) == ""
    problems = _s_valid(
        {"root": root, "files": [TOOLCHAIN_REL], "config": None, "cycle": ""}
    )
    assert all(p.code != "toolchain_green_refused" for p in problems), problems
    found = [p for p in checks(root, {"locks": [], "spikes": []}, None)
             if p["code"] == "toolchain_green_refused"]
    assert found == [], found


def test_the_stamped_skeleton_validates(tmp_path):
    """ORCH-484's ruling, way (A): what the tool stamps validates — the
    skeleton `vsdd new` stamps states no command and no path, and the real
    `vsdd validate` answers ok with nothing of the minimum; one key written
    into the skeleton brings the pair's sentence."""
    root = _mounted(tmp_path)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "new", "toolchain", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    payload = json.loads(out)
    assert payload["path"] == ".factory/specs/architecture/toolchain.toml", payload
    code, out, err = spp.vsdd(root, "validate", "--json", key=key, tmp=tmp_path)
    payload = json.loads(out)
    assert code == 0 and payload["ok"] is True, payload
    assert all(p["code"] != "toolchain_green_refused" for p in payload["problems"]), payload


def test_the_stamped_skeleton_holds_the_close_and_one_key_brings_the_pair(
    tmp_path, monkeypatch
):
    """ORCH-484's ruling, way (A): the stamped skeleton is the absent file's
    case at the close — the specification's close is still held and the
    survey still sends the architect back; a file that states one key is
    judged whole, and one key written into the skeleton brings the pair's
    sentence, D9's refusal word gone from it (r3-C2-3)."""
    from vsdd.state.toolchain import green_minimum_refusal

    skeleton = (
        Path(__file__).resolve().parents[2]
        / "plugins" / "vsdd-factory" / "templates" / "toolchain.toml"
    ).read_text(encoding="utf-8")
    root, data = _spec_close(tmp_path, monkeypatch, toolchain=skeleton)
    assert data["ok"] is False, data
    assert "states no command and no path" in data["error"], data
    _write_toolchain(root, skeleton + '[commands]\ntest = "p"\n')
    message = green_minimum_refusal(root)
    assert "test and test_report stand together or not at all" in message, message
    assert "refused whole" not in message, message


def test_tables_with_no_key_are_the_absent_case(tmp_path):
    """ORCH-484's ruling, way (A): a file whose tables hold no key —
    `[commands]\\n[paths]\\n` — states no command and no path, and the minimum
    reads it as the absent file's case: the refusal is silent, the real
    `vsdd validate` answers ok with nothing of the minimum, and the close's
    absent-file hold names the file with the ruling's own sentence (break:
    the tables' `and section` dropped, the empty tables judged whole)."""
    from vsdd.state.toolchain import (
        green_minimum_absent_refusal,
        green_minimum_refusal,
    )

    root = _mounted(tmp_path)
    _write_toolchain(root, "[commands]\n[paths]\n")
    assert green_minimum_refusal(root) == ""
    assert "states no command and no path" in green_minimum_absent_refusal(root)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "validate", "--json", key=key, tmp=tmp_path)
    payload = json.loads(out)
    assert code == 0 and payload["ok"] is True, payload
    assert all(
        p["code"] != "toolchain_green_refused" for p in payload["problems"]
    ), payload


def test_a_repo_only_file_is_judged_whole(tmp_path):
    """ORCH-484's ruling, way (A): a file whose only key stands under a
    [[repo]] entry is judged whole, not read as the absent case — the
    minimum's ask names the keys it supplies less than, and the close's
    absent-file hold is silent (break: the arm's `return True` gone, the
    [[repo]] keys unseen)."""
    from vsdd.state.toolchain import (
        green_minimum_absent_refusal,
        green_minimum_refusal,
    )

    root = _mounted(tmp_path)
    _write_toolchain(
        root, '[[repo]]\nname = "sub"\n[repo.paths]\ntests = ["tests/**"]\n'
    )
    message = green_minimum_refusal(root)
    assert "supplies less than an empty repository needs" in message, message
    assert "states no command and no path" not in message, message
    assert green_minimum_absent_refusal(root) == ""


def test_the_catch_all_source_is_replaced_in_place(tmp_path):
    """ORCH-440: init's catch-all `source = ["**"]` is no detected value —
    the approved toolchain's [paths].source is planned over it, written in
    place, and the measurement passes; a detected `src/**` and a person's
    two globs stay as D39's answer 2 says, and a toolchain file with no
    [paths].source leaves the catch-all standing."""
    from ._repo import set_keys
    from .state_fixtures import approve_spec, open_cycle
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    body = ('[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n'
            '[paths]\ntests = ["tests/**"]\nsource = ["tally/**"]\n')

    root = _mounted(tmp_path)
    # the class the file names holds a file of its own (the world a real
    # project is in when the class is right; ORCH-915 (iii): a class that
    # classes no file is held back at the application)
    (root / "tally").mkdir(exist_ok=True)
    (root / "tally" / "stats.py").write_text("X = 1\n", encoding="utf-8")
    factory = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'source = ["**"]' in factory, factory
    _write_toolchain(root, body)
    open_cycle(root)
    approve_spec(root)
    plan = toolchain_plan(root)
    row = next(one for one in plan["lines"] if one["key"] == "source")
    assert row["table"] == "paths" and row["value"] == ["tally/**"], row
    assert row["note"] == "replaces the catch-all init wrote", row
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    factory = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'source = ["tally/**"]' in factory, factory
    assert 'source = ["**"]' not in factory, factory

    # a class detection filled with a path, and a person's two globs: set
    # values, never overridden (D39, answer 2)
    for i, globs in ((1, ["src/**"]), (2, ["src/**", "defs/**"])):
        other = _mounted(tmp_path / f"case{i}", name=f"case{i}")
        set_keys(other, "paths", source=globs)
        _write_toolchain(other, body)
        open_cycle(other)
        approve_spec(other)
        plan = toolchain_plan(other)
        assert all(one["key"] != "source" for one in plan["lines"]), plan
        applied = toolchain_apply(other)
        assert applied["state"] in ("applied", "current"), applied
        factory = (other / ".factory" / "factory.toml").read_text(encoding="utf-8")
        assert f"source = {json.dumps(globs)}" in factory, factory

    # a toolchain file with no [paths].source: the catch-all stays
    third = _mounted(tmp_path / "case3", name="case3")
    _write_toolchain(third, '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n')
    open_cycle(third)
    approve_spec(third)
    applied = toolchain_apply(third)
    assert applied["state"] == "applied", applied
    factory = (third / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert 'source = ["**"]' in factory, factory

    # a toolchain file whose own [paths].source is the catch-all: nothing
    # replaces nothing (r4-C1-2) — the plan holds no source line, and after
    # the application the plan reads current instead of rewriting the same
    # bytes on every plan
    fourth = _mounted(tmp_path / "case4", name="case4")
    _write_toolchain(
        fourth,
        '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n'
        '[paths]\ntests = ["tests/**"]\nsource = ["**"]\n',
    )
    open_cycle(fourth)
    approve_spec(fourth)
    plan = toolchain_plan(fourth)
    assert all(one["key"] != "source" for one in plan["lines"]), plan
    applied = toolchain_apply(fourth)
    assert applied["state"] == "applied", applied
    plan = toolchain_plan(fourth)
    assert plan["state"] == "current", plan
    assert all(one["key"] != "source" for one in plan["lines"]), plan


def test_the_settle_note_names_the_refused_file(tmp_path, monkeypatch):
    """ORCH-449: the survey's note for a refused toolchain file carries the
    file's name once, the plan's fault alone riding behind it — the lock,
    hub and factory.toml refusals are printed as they stand."""
    import subprocess

    from .state_fixtures import approve_spec

    def _commit(root):
        subprocess.run(["git", "add", "specs/architecture/toolchain.toml"],
                       cwd=root / ".factory", check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "test: the refused file"],
                       cwd=root / ".factory", check=True, capture_output=True)

    root, _data = _spec_close(tmp_path, monkeypatch, toolchain=TOOLCHAIN_REFUSED,
                              ready=_commit)
    approve_spec(root)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    notes = answer["config"]["notes"]
    joined = " ".join(str(one) for one in notes)
    assert "the toolchain could not be applied" in joined, notes
    assert "[paths].junit_report is not a key" in joined, notes
    assert joined.count(".factory/specs/architecture/toolchain.toml") == 1, notes


def test_refused_at_application_scrubs_and_clips(tmp_path):
    """ORCH-358: the sentence's one helper scrubs the project's paths out of
    the words and clips at the packet's line cap, the cut named."""
    from vsdd.state import packets
    from vsdd.state.toolchain import refused_at_application

    root = _mounted(tmp_path)
    words = refused_at_application("toolchain file", root, f"{root}/x: {'x' * 2000}")
    assert str(root) not in words, words
    assert "x: " in words, words
    assert words.endswith("…"), words
    assert len(words.encode("utf-8")) <= packets._LINE_BYTES + len(" …".encode("utf-8")), words


def test_an_ingest_frame_ctx_keeps_its_done_and_its_guidance(tmp_path):
    """r3-C2-1's ruling: the spec frame's two rows return unless the frame's
    workflow is `spec` — an ingest frame's ctx keeps `architecture` in its
    done set and carries no guidance of the minimum (break: the frame check
    dropped)."""
    import types

    from vsdd.state.surveys import spec as spec_frame

    root = _mounted(tmp_path)
    ctx = types.SimpleNamespace(
        frame=types.SimpleNamespace(workflow="ingest"),
        root=root, cycle="c-1",
        output={"_done": ["synthesis", "architecture"]},
        texts={}, errors=[],
    )
    spec_frame._send_the_architect_back(ctx)
    assert ctx.output["_done"] == ["synthesis", "architecture"], ctx.output
    assert "_green_refusal" not in ctx.output, ctx.output
    assert ctx.texts.get("guidance", "") == "", ctx.texts


def test_the_hold_returns_for_an_ingest_frame(tmp_path, monkeypatch):
    """r3-C2-1: the close's hold row returns unless the frame's workflow is
    `spec` — an ingest frame's ctx whose architecture stage is done and whose
    toolchain file stands absent keeps an empty hold: the minimum is none of
    an ingest's business (break: the frame check dropped from
    _hold_green_toolchain)."""
    import types

    from vsdd.state.surveys import spec as spec_frame

    root = _mounted(tmp_path)
    ctx = types.SimpleNamespace(
        frame=types.SimpleNamespace(workflow="ingest"),
        root=root, cycle="c-1", run_id="r-1", hold=[],
    )
    monkeypatch.setattr(spec_frame, "close_rule", lambda _ctx: True)
    monkeypatch.setattr(
        spec_frame, "steps_list_of",
        lambda _ctx: [{"step": {"name": "architecture"}, "status": "done"}],
    )
    spec_frame._hold_green_toolchain(ctx)
    assert ctx.hold == [], ctx.hold


def test_the_guidance_carries_both_texts_after_the_held_close(tmp_path, monkeypatch):
    """r3-C2-1: the held close's sentence is joined to what the guidance
    answers — the sentence rides alone when no caller's guidance was given,
    and a caller's `--guidance-uri` and the sentence ride together (break:
    the overwrite)."""
    _root, held = _spec_close(tmp_path, monkeypatch)
    assert held["ok"] is False, held
    assert "toolchain.toml" in held["error"], held
    key = spp.caller_key(_root)
    code, out, err = spp.vsdd(_root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    guidance = answer["config"]["guidance"]
    assert "[paths].tests" in guidance, guidance
    code, out, err = spp.vsdd(
        _root, "survey", "spec", "--guidance-uri", "please write the file",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, (out, err)
    guidance = json.loads(out)["config"]["guidance"]
    assert guidance.startswith("please write the file"), guidance
    assert "[paths].tests" in guidance, guidance


def test_the_green_minimum_names_both_commands_of_a_paths_alone_file(tmp_path):
    """ORCH-374: a greenfield file of [paths] alone is refused naming
    [commands].test and [commands].test_report both — the pair's own
    sentence does not stand for a file that holds neither key."""
    from vsdd.state.toolchain import green_minimum_refusal

    root = _mounted(tmp_path)
    _write_toolchain(root, '[paths]\ntests = ["tests/**"]\n')
    message = green_minimum_refusal(root)
    assert "supplies less than an empty repository needs" in message, message
    assert "[commands].test" in message, message
    assert "[commands].test_report" in message, message


def test_the_flush_does_not_refuse_a_file_the_write_took(tmp_path, monkeypatch):
    """r3-C1-1, way (b): a greenfield file the write check took — the pair
    whole, [paths].tests still unset — never refuses the opening flush: the
    real survey runs to its close and the real `vsdd validate` carries the
    minimum's report (`toolchain_green_refused`) instead."""
    commands_only = '[commands]\ntest = "uv run pytest"\n' \
        'test_report = "junit:build/junit.xml"\n'
    root, data = _spec_close(tmp_path, monkeypatch, toolchain=commands_only)
    assert "stay uncommitted" not in str(data.get("error", "")), data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert data["ok"] is True, data
    rel = ".factory/specs/architecture/toolchain.toml"
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "validate", rel, "--json", key=key, tmp=tmp_path)
    assert code == 1, (out, err)
    green = [p for p in json.loads(out)["problems"]
             if p["code"] == "toolchain_green_refused"]
    assert green, out
    assert "[paths].tests" in green[0]["message"], out


def test_the_spec_gate_reports_the_green_minimum(tmp_path):
    """r3-C1-1, way (b): the spec gate's S-VALID carries the empty
    repository's minimum as its own error-grade problem, the file its
    finding, though the per-file check the flush reads carries it no
    more."""
    root = _mounted(tmp_path)
    _write_toolchain(root, '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n')
    from vsdd.gates.gate_spec import _s_valid
    from vsdd.state.artifacts import check_paths

    rel = ".factory/specs/architecture/toolchain.toml"
    assert all(p.code != "toolchain_green_refused"
               for p in check_paths(root, [rel], config=None, references=False))
    problems = _s_valid({
        "root": root, "files": [rel], "config": None, "cycle": "",
    })
    problem = next(p for p in problems if p.code == "toolchain_green_refused")
    assert problem.severity == "error", problem
    assert "[paths].tests" in problem.message, problem


def test_status_reports_the_green_minimum(tmp_path):
    """r3-C1-1, way (b): the empty repository's minimum is a problem of
    status, beside the refused-file problem the status already carried."""
    root = _mounted(tmp_path)
    _write_toolchain(root, '[commands]\ntest = "p"\ntest_report = "junit:j.xml"\n')
    from vsdd.state.status_checks import checks

    found = [p for p in checks(root, {"locks": [], "spikes": []}, None)
             if p["code"] == "toolchain_green_refused"]
    assert found, "no toolchain_green_refused problem"
    assert "[paths].tests" in found[0]["text"], found
    assert ".factory/specs/architecture/toolchain.toml" in found[0]["fix"], found


def test_a_file_with_test_alone_outside_the_scope_reads_pending(tmp_path):
    """ORCH-450, way (B): outside the empty repository's scope — a release
    baseline standing — a file whose [commands] hold `test` alone is not
    refused: the plan reads pending, the [commands].test line its line, and
    the route asks a person for the rest."""
    from .state_fixtures import approve_spec, open_cycle
    from .survey_plan_project import release_baseline
    from vsdd.state.toolchain import toolchain_plan

    root = _mounted(tmp_path)
    _write_toolchain(root, '[commands]\ntest = "pytest"\n')
    open_cycle(root)
    approve_spec(root)
    release_baseline(root)
    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert {"table": "commands", "key": "test", "value": "pytest"} \
        in plan["lines"], plan


def test_validate_reports_the_green_minimum(tmp_path):
    """ORCH-374, part 4: the real `vsdd validate` reports a toolchain file
    that supplies less than an empty repository needs."""
    root = _mounted(tmp_path)
    rel = ".factory/specs/architecture/toolchain.toml"
    _write_toolchain(root, TOOLCHAIN_VALID)
    key = sup.spp.caller_key(root)
    code, out, err = sup.spp.vsdd(root, "validate", rel, "--json", key=key, tmp=tmp_path)
    assert code == 1, (out, err)
    problems = json.loads(out)["problems"]
    green = [p for p in problems if p["code"] == "toolchain_green_refused"]
    assert green, problems
    assert "[paths].tests" in green[0]["message"], green


def _spec_close(tmp_path, monkeypatch, *, toolchain=None, test_command=False,
                ready=None):
    """A real spec survey and checkpoint whose spec gate passes, the answer
    read back; `toolchain` is written before the survey when given, and
    ``ready(root)`` runs then too."""
    from vsdd.state import gate_evidence

    root = spp.make(tmp_path)
    if toolchain is not None:
        _write_toolchain(root, toolchain)
        if ready is not None:
            ready(root)
    if test_command:
        key = spp.caller_key(root)
        code, out, err = spp.vsdd(
            root, "config", "set", "commands.test", "pytest", tmp=tmp_path
        )
        assert code == 0, (out, err)

    def spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": True, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", spec_gate)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = json.loads(out)["run_id"]
    # the architecture stage judged: the absent-file hold asks the run that
    # has passed it (ORCH-374, part 4)
    spp.step_record(root, run_id, "architecture", workflow="spec", subject="")
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    # the review pass accounts for the live specification scope, as a real
    # specification loop's reviewer record does (the arrangement of
    # test_wf_feature_close.py: the gate's own items, covered)
    live = gate_spec.items(root, "spec", "") or []
    coverage = [
        {"item": one, "state": "checked", "note": "shown"}
        for one in live if isinstance(one, str)
    ]
    head = head_sha(root)
    steps_store.store_step(root, {
        "step": {"run": run_id, "name": "review-adversary-l1-p1",
                 "workflow": "spec", "subject": "", "method": "review-specs",
                 "loop": 1, "pass": 1, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": [], "claim_checks": [],
                 "coverage": coverage}},
        "vsdd-factory:adversary", head)
    code, out, err = spp.vsdd(
        root, "checkpoint", "spec", "--run", run_id, "--json", key=key, tmp=tmp_path
    )
    return root, json.loads(out)


def test_the_spec_close_holds_for_the_absent_toolchain_file(tmp_path, monkeypatch):
    """ORCH-374, part 4: a greenfield specification does not converge while
    the toolchain file is absent — the checkpoint ends with the hold's fault,
    the three keys named, and no `spec` decision opens."""
    _root, data = _spec_close(tmp_path, monkeypatch)
    assert data["ok"] is False, data
    assert "toolchain.toml is absent" in data["error"], data
    assert "[commands].test" in data["error"], data
    assert "[commands].test_report" in data["error"], data
    assert "[paths].tests" in data["error"], data
    assert data["decisions"] == [], data
    assert data["status"] == "partial", data


def test_a_project_with_a_test_command_is_not_asked(tmp_path, monkeypatch):
    """ORCH-374, part 4: a project whose factory.toml holds a test command is
    not asked for the file — the close runs with no toolchain file at all."""
    _root, data = _spec_close(tmp_path, monkeypatch, test_command=True)
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert data["status"] == "needs_human", data
    assert data["ok"] is True, data


def test_the_spec_close_converges_with_the_whole_file(tmp_path, monkeypatch):
    """ORCH-374, part 4 and ORCH-358: with the whole greenfield file the
    close runs, and the packet's toolchain lines are the lines the approval
    will write."""
    whole = (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")
    root, data = _spec_close(tmp_path, monkeypatch, toolchain=whole)
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert "- [commands] test = uv run --no-project python -m pytest" in packet, packet
    # the classes init's factory.toml leaves unset are the lines the approval
    # writes; the shipped init pre-fills tests, so it is not among them
    assert "- [paths] repo_config = ['.gitignore']" in packet, packet
    assert "- [paths] manifests = ['pyproject.toml']" in packet, packet
    assert "no toolchain line is planned yet" not in packet, packet


def test_the_spec_close_names_a_refused_file(tmp_path, monkeypatch):
    """ORCH-358: the packet of a close whose toolchain file is refused names
    the refusal and the file, in the words the ingest frame's toolchain row
    prints — the declared 'no line planned' line stands for it no more."""
    def _commit(root):
        import subprocess

        subprocess.run(["git", "add", "specs/architecture/toolchain.toml"],
                       cwd=root / ".factory", check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "test: the refused file"],
                       cwd=root / ".factory", check=True, capture_output=True)

    # the refused file is committed: a state flush of it would refuse the
    # survey, and the leg's file stood written before the packet reads it
    root, data = _spec_close(tmp_path, monkeypatch, toolchain=TOOLCHAIN_REFUSED,
                             ready=_commit)
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    # ORCH-449: the plan's error is the fault alone; the frame's reader —
    # the sentence's one helper — names the file, with this frame's own noun
    # (was: "- the recovered toolchain would be refused at its application: "
    # "[paths].junit_report is not a key", the ingest's noun, the file's
    # name read from the plan's error).
    assert (
        "- the toolchain file would be refused at its application: "
        ".factory/specs/architecture/toolchain.toml: [paths].junit_report "
        "is not a key"
    ) in packet, packet
    assert "no toolchain line is planned yet" not in packet, packet


def test_the_spec_close_says_when_nothing_is_unset(tmp_path, monkeypatch):
    """ORCH-358: a file whose keys are all set in factory.toml reads
    'current', and the packet says the file sets nothing that is unset."""
    whole = (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8")

    def ready(root):
        for name, value in (
            ("commands.test", "pytest"),
            ("commands.test_report", "junit:build/junit.xml"),
            ("paths.tests", '["tests/**"]'),
            ("paths.repo_config", '[".gitignore"]'),
            ("paths.manifests", '["pyproject.toml"]'),
        ):
            code, out, err = spp.vsdd(root, "config", "set", name, value, tmp=tmp_path)
            assert code == 0, (out, err)

    root, data = _spec_close(tmp_path, monkeypatch, toolchain=whole, ready=ready)
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert "- the toolchain file sets nothing that is unset" in packet, packet
# ------------------------------------------------------ ORCH-390, the stuck ---


def _stuck_checkpoint(tmp_path, monkeypatch, findings, second=None):
    """A cycle the stuck rule stops: two stage-full runs, then two runless
    ones (the arrangement of test_survey_plan_close.py T20), the review
    passes of the loop stored with the last pass's open ``findings`` — and,
    when ``second`` is given, a second desk reviewer of the last pass
    (the loops run one reviewer a part per pass, ORCH-390); the stuck packet
    read back."""
    import time

    from vsdd.state import gate_evidence

    def failing_spec_gate(root, subject, run, wait=0, retry=""):
        return {"ok": True, "passed": False, "state": "ok", "error": ""}

    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", failing_spec_gate)
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    for stage in ("review", "intake"):
        code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                                   tmp=tmp_path)
        run_id = json.loads(out)["run_id"]
        spp.step_record(root, run_id, stage, workflow="spec", subject="")
        if stage == "intake":
            from vsdd.hooks.gitfs import head_sha
            from vsdd.state import steps as steps_store

            head = head_sha(root)
            for pass_, items in ((1, []), (2, []), (3, findings)):
                record = {
                    "step": {"run": run_id,
                             "name": f"review-adversary-l1-p{pass_}",
                             "workflow": "spec", "subject": "",
                             "method": "review-specs", "loop": 1,
                             "pass": pass_, "attempt": 1},
                    "status": "done", "summary": "", "head": head,
                    "artifacts": [], "gates": [],
                    "data": {"reviewed_sha": head, "findings": items,
                             "claim_checks": [], "coverage": []},
                }
                steps_store.store_step(root, record, "vsdd-factory:adversary",
                                       head)
            if second:
                record = {
                    "step": {"run": run_id, "name": "review-prd-l1-p3",
                             "workflow": "spec", "subject": "",
                             "method": "review-prd", "loop": 1,
                             "pass": 3, "attempt": 1},
                    "status": "done", "summary": "", "head": head,
                    "artifacts": [], "gates": [],
                    "data": {"reviewed_sha": head, "findings": second,
                             "claim_checks": [], "coverage": []},
                }
                steps_store.store_step(root, record, "vsdd-factory:prd", head)
        code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                                   "--json", key=key, tmp=tmp_path)
        assert code != 2, out  # a held close exits 1; only a usage error is 2
        time.sleep(1.1)
    data = {}
    for _expected in (1, 2):
        code, out, _err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                                   tmp=tmp_path)
        empty = json.loads(out)["run_id"]
        code, out, _err = spp.vsdd(root, "checkpoint", "spec", "--run", empty,
                                   "--json", key=key, tmp=tmp_path)
        assert code != 2, out  # a held close exits 1; only a usage error is 2
        data = json.loads(out)
    return root, data


def _finding(key: str) -> dict:
    return {
        "key": key, "title": f"The {key}", "severity": "low",
        "category": "code", "scope": "spec", "owner": "product-owner",
        "location": {"path": ".factory/specs/product/prd.md",
                     "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1", "repro": "read it", "observed": "wrong",
        "expected": "right",
    }


def test_the_stuck_packet_names_the_loop_and_the_findings(tmp_path, monkeypatch):
    """ORCH-390: the packet of a blocked decision whose reason is `stuck`
    names the loop at its cap with its counts as the store holds them and
    the open findings of the last review pass — every reviewer of that pass,
    the spec and feature loops running one desk reviewer a part — the first
    eight and the count of the rest; and the merge row's 'the delivery said'
    repeats nothing, the stuck detail naming no delivery."""
    findings = [_finding("code:a")]
    second = [_finding("code:b"), _finding("code:c")]
    root, data = _stuck_checkpoint(tmp_path, monkeypatch, findings, second=second)
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "blocked.spec.md").read_text(encoding="utf-8")
    assert "- the kind is stuck" in packet, packet
    assert "- the spec loop at its cap: rounds used 3 of 3, passes counted 3" \
        in packet, packet
    assert "- the last review pass left open: code:a, code:b, code:c" in packet, packet
    assert "the delivery said" not in packet, packet


def test_the_held_close_sends_the_architect_back(tmp_path, monkeypatch):
    """ORCH-374: after the checkpoint held the close for the absent
    toolchain file, the next `vsdd survey spec` answers a done set without
    `architecture` — the run's architecture step writes the file — and the
    run's config.guidance carries the hold's sentence with the three key
    names, no guidance the caller typed standing in the way."""
    _root, held = _spec_close(tmp_path, monkeypatch)
    assert held["ok"] is False, held
    assert "toolchain.toml is absent" in held["error"], held
    key = spp.caller_key(_root)
    code, out, err = spp.vsdd(_root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert "architecture" not in answer["done"], answer
    guidance = answer["config"]["guidance"]
    assert "[commands].test" in guidance, guidance
    assert "[commands].test_report" in guidance, guidance
    assert "[paths].tests" in guidance, guidance


def test_the_stuck_packet_cuts_the_ids_and_names_the_retry(tmp_path, monkeypatch):
    """ORCH-390: more than eight open findings show the first eight and the
    count of the rest, and the stuck packet's retry line says what retry
    does for a stuck unit — the frame's next step, no blocked step."""
    findings = [_finding(f"code:{n}") for n in range(10)]
    root, _data = _stuck_checkpoint(tmp_path, monkeypatch, findings)
    packet = (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
              / "blocked.spec.md").read_text(encoding="utf-8")
    ids = ", ".join(f"code:{n}" for n in range(8))
    assert f"- the last review pass left open: {ids} (2 more)" in packet, packet
    assert "  - runs the frame's next step once more with your note as " \
        "guidance and keeps every stage that is done" in packet, packet
    assert "runs the blocked step once more" not in packet, packet
