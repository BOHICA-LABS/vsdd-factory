"""ORCH-754 (the round fix-spec-closes-on-failed-scenarios): the close of a
judged frame is judged by every review loop of the frame — the unit's own
and the scenario loop — by the one table the unit's own loop is judged by
(``unit_outcome.verdict_closes``; RS P9 a).

Measured through the real ``bin/vsdd`` (a subprocess, a scratch HOME, a
fresh caller marker a call) on projects of the landed builders, the worlds
of the round's measure: on the base e531b553 a specification whose
specification loop converged and whose scenario loop ended at two passes
with one high finding open (its verdict ``failed``, ``no_result``) closed
anyway — ``vsdd checkpoint spec --run <id> --outcome failed --json``
answered exit 0, status ``needs_human``, the decision ``spec`` and the
closure closed; the packet said 'the specification is ready to approve'.
The scenario review's holdout findings were still unreviewed when the
specification was handed to the person as ready to approve.

The case that rides, fix-spec-close-packet-C2-1: where one loop stopped at
its cap and another ended neither way, the packet's summary names the cap
and its count first and the loop that ended neither way beside it, after a
semicolon. And the feature frame's standard route is judged as the
``spec`` frame's, by the same table, the page's one sentence replaced.

No case starts a session; every finding of the scenario reviewer is a
walled finding (topics/walled-findings.md) and is asserted never to stand
in clear in a packet, a decision record, a closure or an answer of these
worlds.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from . import survey_plan_project as spp

NEXT = Path(__file__).resolve().parents[2]
BIN = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"
FIXTURES = Path(__file__).parent / "fixtures" / "packet_sections"

CYCLE = spp.CYCLE

#: The specification loop's two open findings of the round's measure (in
#: clear, of the unit's own loop, which the packet prints in clear).
ITER = "spec:e-iter-001-contradicts"
ITER_TITLE = "E-ITER-001 contradicts itself on the exhausted remainder"
CLAIM = "spec:vp-002-claim-not-fixed"
CLAIM_TITLE = "claim E-INPUT-002-uncredited in VP-002 is not fixed"

#: The scenario loop's walled finding of the measure: its key, its title and
#: its holdout path stand nowhere in clear in these worlds' answers.
HID = "scenarios:hs-001-two-readings"
HID_TITLE = "the clause of .factory/holdout/HS-001.md reads two ways"

SECRETS = (HID, HID_TITLE, "HS-001", ".factory/holdout", "reads two ways")


def _finding(key: str, title: str, *, severity: str = "high",
             path: str = ".factory/specs/product/prd.md") -> dict:
    return {
        "key": key, "title": title, "severity": severity,
        "category": "code", "scope": "spec", "owner": "product-owner",
        "location": {"path": path, "line_start": 1, "line_end": 2},
        "spec_ref": "BC-1", "repro": "read it", "observed": "wrong",
        "expected": "right",
    }


def _hidden(*, path: str = ".factory/holdout/HS-001.md") -> dict:
    return _finding(HID, HID_TITLE, path=path)


def _passing(root, subject, run, wait=0, retry=""):
    return {"ok": True, "passed": True, "state": "ok", "error": ""}


def _review(run_id: str, head: str, *, workflow: str, pass_: int, findings: list,
            coverage: list, method: str = "review-specs", subject: str = "",
            name: str = "review-adversary") -> dict:
    return {
        "step": {"run": run_id, "name": f"{name}-l1-p{pass_}",
                 "workflow": workflow, "subject": subject, "method": method,
                 "loop": 1, "pass": pass_, "attempt": 1},
        "status": "done", "summary": "", "head": head, "artifacts": [],
        "gates": [],
        "data": {"reviewed_sha": head, "findings": list(findings),
                 "claim_checks": [], "coverage": list(coverage)},
    }


def real(root, home, *args, key=""):
    """One run of the real ``bin/vsdd``: a subprocess, HOME a scratch
    folder, bytecode off (nothing under next/plugins is left behind)."""
    env = {"HOME": str(home), "PATH": os.environ["PATH"],
           "PYTHONDONTWRITEBYTECODE": "1"}
    for name in ("UV_CACHE_DIR", "UV_PYTHON", "LANG", "LC_ALL", "TMPDIR"):
        if os.environ.get(name):
            env[name] = os.environ[name]
    if key:
        env["VSDD_CALLER"] = key
    done = subprocess.run([str(BIN), "-C", str(root), *args], env=env,
                          stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=300)
    return done.returncode, done.stdout, done.stderr


def _answer(out: str) -> dict:
    try:
        return json.loads(out)
    except Exception:
        return {"NOT_JSON": out[:2000]}


def _spec_root(tmp_path):
    """The builders' project, the greenfield toolchain whole and every key
    it sets already set: no planned line, no absent-file hold."""
    root = spp.make(tmp_path)
    toolchain = root / ".factory" / "specs" / "architecture" / "toolchain.toml"
    toolchain.parent.mkdir(parents=True, exist_ok=True)
    toolchain.write_text(
        (FIXTURES / "toolchain-r3-whole.toml").read_text(encoding="utf-8"),
        encoding="utf-8")
    for name, value in (("commands.test", "pytest"),
                        ("commands.test_report", "junit:build/junit.xml"),
                        ("paths.tests", '["tests/**"]'),
                        ("paths.repo_config", '[".gitignore"]'),
                        ("paths.manifests", '["pyproject.toml"]')):
        code, out, err = spp.vsdd(root, "config", "set", name, value,
                                  tmp=tmp_path)
        assert code == 0, (out, err)
    return root


def _stored(root, tmp_path, run_id, *, passes=(), scenarios=(), blocked=()):
    """The run's architecture done, the own loop's passes and the scenario
    loop's passes stored as the step records the review stores them; a
    ``blocked`` record of the scenario reviewer beside them."""
    from vsdd.gates import gate_spec
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    spp.step_record(root, run_id, "architecture", workflow="spec", subject="")
    head = head_sha(root)
    live = gate_spec.items(root, "spec", "") or []
    coverage = [{"item": one, "state": "checked", "note": "shown"}
                for one in live if isinstance(one, str)]
    for pass_, findings in passes:
        steps_store.store_step(
            root, _review(run_id, head, workflow="spec", pass_=pass_,
                          findings=findings, coverage=coverage),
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
    for record in blocked:
        steps_store.store_step(root, record, "vsdd-factory:scenario-reviewer",
                               head)
    return head, scenario_coverage


#: The reason a scenario reviewer that could not review gives as a matter of
#: course: it names the scenario file it could not read. Printed in a
#: decision's packet, it would carry the scenario path over the wall
#: (fix-spec-closes-on-failed-scenarios-C1-2).
BLOCKED_REASON = ("the scenario .factory/holdout/HS-001.md says the median of "
                  "[1, 2] is 1.5 and the product spec says 1; I cannot "
                  "review it")


def _scenario_blocked_record(run_id: str, head: str, pass_: int = 1, *,
                             workflow: str = "spec",
                             reason: str = "the holdout directory holds no "
                                           "scenario") -> dict:
    """The scenario reviewer's blocked pass: kind ``reviewer_blocked``
    (topics/human-stops.md: ``blocked`` with the reason ``reviewer`` opens
    at once, the first time)."""
    return {
        "step": {"run": run_id, "name": f"review-scenarios-l1-p{pass_}",
                 "workflow": workflow, "subject": "scenarios",
                 "method": "review-scenarios", "loop": 1, "pass": pass_,
                 "attempt": 1},
        "status": "blocked",
        "summary": "the scenario reviewer could not read the holdout",
        "head": head, "artifacts": [], "gates": [],
        "blocked": {"kind": "reviewer_blocked", "reason": reason},
        "data": {},
    }


def _checkpoint(root, home, run_id, *extra):
    code, out, err = real(root, home, "checkpoint", "spec", "--run", run_id,
                          *extra, "--json", key=spp.caller_key(root))
    assert out.strip(), (code, err)
    return code, _answer(out), err


def _survey(root, home):
    code, out, err = real(root, home, "survey", "spec", "--json",
                          key=spp.caller_key(root))
    assert code == 0, (out, err)
    return _answer(out)


def _decision_files(root, cycle: str = CYCLE) -> list:
    directory = root / ".factory" / "cycles" / cycle / "decisions"
    return sorted(one.name for one in directory.iterdir()) if directory.is_dir() else []


def _no_scenario_finding_in_clear(root, cycle, *texts, workflow="spec"):
    """No key, no title and no holdout path of a scenario finding in clear
    in any of the given texts (packets, records, answers)."""
    from vsdd.state.cycles import closure_read

    texts = [one for one in texts if one]
    closure = json.dumps(closure_read(root, cycle, workflow, "") or {},
                         default=str)
    for path in (root / ".factory" / "cycles" / cycle / "decisions").glob("*.md"):
        texts.append(path.read_text(encoding="utf-8"))
    texts.append(closure)
    for text in texts:
        for secret in SECRETS:
            assert secret not in text, (secret, text[:800])


def _held_world(tmp_path, *, outcome=(), scenarios=((1, "open"), (2, "open")),
                hidden=False, own=((1, []),)):
    """The measure's world: the specification loop converged in one clean
    pass (``own``); the scenario loop at ``scenarios`` —
    ``(pass, "open"|"clean")`` — through the real survey and checkpoint.
    Answers ``(root, home, code, answer)``."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    if hidden:
        # after the survey, as the measure's world does: the holdout file is
        # the specification's own evidence, uncommitted beside the run
        place = root / ".factory" / "holdout" / "HS-001.md"
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text("---\nid: HS-001\ntitle: a hidden scenario\n---\n# HS-001\n\n"
                         "Given a list, the median is its middle value.\n",
                         encoding="utf-8")
    stored_scenarios = [(pass_, [_hidden()] if what == "open" else [])
                        for pass_, what in scenarios]
    _stored(root, tmp_path, run_id, passes=list(own), scenarios=stored_scenarios)
    code, data, err = _checkpoint(root, home, run_id, *outcome)
    return root, home, code, data


# ------------------------------------------------------- the gate's close ---


def test_a_failed_scenario_loop_holds_the_close(tmp_path):
    """(1) RED ON THE BASE e531b553: the checkpoint closed the unit (exit 0,
    ``needs_human``, the ``spec`` decision, the closure closed) while the
    scenario review's verdict stood failed with two passes on record. The
    close holds: exit 1, status ``partial``, no decision, no
    ``decisions/spec.md``, the closure open with no verdict, and the hold's
    line names the scenario review and the count against the cap."""
    root, home, code, data = _held_world(tmp_path)
    assert code == 1, data
    assert data["ok"] is False, data
    assert data["status"] == "partial", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "spec.md" not in _decision_files(root), _decision_files(root)
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "spec", "") or {}
    assert closure.get("state", "") != "closed", closure
    assert "verdict" not in closure, closure
    assert "the scenario review verdict is failed (no_result)" in data["error"], data
    assert "rounds used 2 of the cap 3" in data["error"], data
    code2, out2, _err = real(root, home, "status", "--json",
                             key=spp.caller_key(root))
    listed = [one.get("id", "") for one in (_answer(out2).get("decisions") or [])]
    assert not [one for one in listed if one == "spec"], listed


def test_a_failed_scenario_loop_holds_under_outcome_failed(tmp_path):
    """(2) The script's own word decides nothing: the same world under
    ``--outcome failed`` holds the close, status ``failed``. RED ON THE
    BASE: exit 0, ``needs_human``, ``[spec]``."""
    root, home, code, data = _held_world(tmp_path, outcome=("--outcome", "failed"))
    assert code == 1, data
    assert data["ok"] is False, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review verdict is failed (no_result)" in data["error"], data
    _no_scenario_finding_in_clear(root, CYCLE, json.dumps(data, default=str))


def test_a_capped_own_loop_and_a_failed_scenario_loop_hold(tmp_path):
    """(3) The specification loop stopped at its cap with a finding open and
    the scenario loop failed: held the same — no ``spec`` decision opens for
    a specification whose scenario review did not end. RED ON THE BASE."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    _stored(root, tmp_path, run_id,
            passes=[(1, [_finding(ITER, ITER_TITLE)]),
                    (2, [_finding(ITER, ITER_TITLE)]),
                    (3, [_finding(ITER, ITER_TITLE)])],
            scenarios=[(1, [_hidden()]), (2, [_hidden()])])
    code, data, err = _checkpoint(root, home, run_id, "--outcome", "failed")
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review verdict is failed (no_result)" in data["error"], data


def test_the_next_survey_enters_the_review_stage_again(tmp_path):
    """(4) After the held close the next survey answers ``ok`` with no
    ``review`` in done — the script enters the review stage again — and the
    two loops' counts stand. RED ON THE BASE: the unit closed, and the
    survey answers for a closed cycle."""  # measured with the commit
    root, home, code, data = _held_world(tmp_path)
    assert code == 1, data
    answer = _survey(root, home)
    assert "review" not in (answer.get("done") or []), answer
    assert answer.get("rounds_used") == 1, answer
    frame = ((answer.get("config") or {}).get("frame") or {})
    assert frame.get("scenario_rounds_used") == 2, answer


def test_a_third_clean_scenario_pass_closes(tmp_path):
    """The hold is no dead end: a third scenario pass stored clean, and the
    checkpoint closes with the ``spec`` decision — three scenario passes on
    one head stand at the cap (fix-spec-close-packet), so the packet names
    the cap and its open finding count, not 'ready to approve'."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    from vsdd.state import steps as steps_store

    head, coverage = _stored(root, tmp_path, run_id, passes=[(1, [])],
                             scenarios=[(1, [_hidden()]), (2, [_hidden()])])
    steps_store.store_step(
        root, _review(run_id, head, workflow="spec", pass_=3, findings=[],
                      coverage=coverage, method="review-scenarios",
                      subject="scenarios", name="review-scenarios"),
        "vsdd-factory:scenario-reviewer", head)
    code, data, err = _checkpoint(root, home, run_id)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    lines = packet.splitlines()
    assert lines[2] == ("the specification's review stopped at its cap with "
                        "1 finding open"), packet
    assert "- the scenario review blocked (cap): 3 passes, 3 rounds used" \
        in lines, packet
    _no_scenario_finding_in_clear(root, CYCLE, packet, json.dumps(data, default=str))


def test_a_blocked_scenario_reviewer_opens_blocked_at_once(tmp_path):
    """(5) The scenario reviewer's first pass stored as a blocked step
    record of kind ``reviewer_blocked``: ``blocked.spec`` opens at once with
    the scenario review named, status ``blocked``, and no ``spec`` decision.
    The decision's review lines carry the counted pass's open finding as its
    walled key and severity, never in clear. RED ON THE BASE: exit 0,
    ``needs_human``, ``[spec]`` — the blocked record opened nothing."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.verdicts import walled_key

    head = head_sha(root)
    _stored(root, tmp_path, run_id, passes=[(1, [])],
            scenarios=[(1, [_hidden()])],
            blocked=[_scenario_blocked_record(run_id, head, pass_=2)])
    code, data, err = _checkpoint(root, home, run_id)
    assert code == 1, data
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data
    assert data["decisions"][0]["summary"] == ("the scenario review: a reviewer "
                                               "returned blocked"), data
    assert "the scenario review verdict holds (reviewer_blocked)" in data["error"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "blocked.spec.md").read_text(encoding="utf-8")
    assert "the scenario review" in packet, packet
    assert f"blocking: {walled_key(HID)} (high): details are inside the holdout wall" \
        in packet, packet
    _no_scenario_finding_in_clear(root, CYCLE, packet, json.dumps(data, default=str))


def test_a_blocked_scenario_reviewers_reason_stands_behind_the_wall(tmp_path):
    """(5) fix-spec-closes-on-failed-scenarios-C1-2: the blocked step record
    is the scenario reviewer's, and the reason it blocked with names the
    scenario it could not review. The packet prints the wall's line in the
    reason's place — the step's name, method and kind lines kept — and no
    scenario path or quote stands in clear. RED ON THE WORKTREE BEFORE THE
    MASK: the packet printed '- the step's whole reason: the scenario
    .factory/holdout/HS-001.md says the median of [1, 2] is 1.5 ...'
    beside the masked finding line."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    from vsdd.hooks.gitfs import head_sha

    head = head_sha(root)
    _stored(root, tmp_path, run_id, passes=[(1, [])],
            scenarios=[(1, [_hidden()])],
            blocked=[_scenario_blocked_record(run_id, head, pass_=2,
                                              reason=BLOCKED_REASON)])
    code, data, err = _checkpoint(root, home, run_id)
    assert code == 1, data
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "blocked.spec.md").read_text(encoding="utf-8")
    assert "- the blocked step is review-scenarios-l1-p2 (method " \
        "review-scenarios)" in packet, packet
    assert "- the kind is reviewer" in packet, packet
    assert "- the step's whole reason: details are inside the holdout wall" \
        in packet, packet
    for secret in ("HS-001", ".factory/holdout", "median of [1, 2]"):
        assert secret not in packet, (secret, packet)
    _no_scenario_finding_in_clear(root, CYCLE, packet, json.dumps(data, default=str))


def test_the_walled_loop_mask_holds_by_each_member_alone():
    """fix-spec-closes-on-failed-scenarios-C2-1: :func:`._walled_loop`'s
    mask is held a member at a time. The subject member covers the
    product-owner's steps of the scenario loop (spec.js: scenarios-check
    and fix-scenarios-l1-p<n>, subject ``scenarios``, agent
    product-owner); the agent member covers the scenario reviewer's
    records of any subject; a record of neither is unwalled. Every blocked
    record the landed tests store carries both, so the mask is called
    directly, a cell a member."""
    from vsdd.state.surveys import packet

    assert packet._walled_loop({"subject": "scenarios"},
                               {"agent_type": "vsdd-factory:product-owner"})
    assert packet._walled_loop({"subject": ""},
                               {"agent_type": "vsdd-factory:scenario-reviewer"})
    assert not packet._walled_loop(
        {"subject": ""}, {"agent_type": "vsdd-factory:adversary"})


def test_the_stuck_limit_opens_blocked_and_the_packet_names_the_scenario_loop(tmp_path):
    """(6) Runs with no new record after the held close open
    ``blocked.spec`` with the reason ``stuck`` at the limit, and its packet
    names the scenario loop's counts and its last pass's findings — every
    key as its walled key, none in clear. RED ON THE BASE: the first
    checkpoint closed the unit, and no stuck decision stood."""
    root, home, code, data = _held_world(tmp_path)
    assert code == 1, data
    for _run in (0, 1):
        time.sleep(1.1)  # the runless count reads whole-second stamps
        answer = _survey(root, home)
        code, data, err = _checkpoint(root, home, answer["run_id"])
    assert code != 2, data  # the stuck decision opens; a hold's exit is 1
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "blocked.spec.md").read_text(encoding="utf-8")
    assert "- the scenario loop: rounds used 2 of 3, passes counted 2" in packet, packet
    from vsdd.state.verdicts import walled_key

    assert f"- the scenario review's last pass left open: {walled_key(HID)}" \
        in packet, packet
    _no_scenario_finding_in_clear(root, CYCLE, packet, json.dumps(data, default=str))


def test_the_stuck_packet_prints_no_scenario_lines_without_a_pass(tmp_path):
    """(6) The stuck packet of a frame whose scenario loop holds no pass:
    the packet names the run's own loop and no scenario line — a loop with
    no counted pass prints neither its counts nor a last pass's keys. Guards
    the clause ``if not loop_passes: return lines`` of _stuck_lines: taken
    out, the packet printed '- the scenario loop: rounds used 0 of 3,
    passes counted 0' and '- the scenario review's last pass left open:
    none'."""
    root, home, code, data = _held_world(tmp_path, scenarios=(), hidden=True)
    assert code == 1, data
    # the holdout file is the person's own evidence: the person commits it
    # into the state repo (the machine's commit step refuses the wall's
    # paths), so the resurveys the stuck limit needs can run
    import subprocess

    from .state_fixtures import git_env

    who = git_env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                  GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    for argv in (["git", "add", "-f", "holdout/HS-001.md"],
                 ["git", "commit", "-qm", "test: the hidden scenario"]):
        done = subprocess.run(argv, cwd=root / ".factory",
                              capture_output=True, text=True, env=who)
        assert done.returncode == 0, (argv, done.stdout, done.stderr)
    for _run in (0, 1):
        time.sleep(1.1)  # the runless count reads whole-second stamps
        answer = _survey(root, home)
        code, data, err = _checkpoint(root, home, answer["run_id"])
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.spec"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "blocked.spec.md").read_text(encoding="utf-8")
    assert "- the spec loop" in packet, packet
    assert "- the scenario loop" not in packet, packet
    assert "- the scenario review's last pass left open" not in packet, packet
    _no_scenario_finding_in_clear(root, CYCLE, packet, json.dumps(data, default=str))


# ------------------------------------------------------------ the bound ----


def test_a_converged_scenario_loop_closes_as_today(tmp_path):
    """(7) The bound: the scenario loop converged — the close as on the
    base, both loops' lines in the packet."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    _stored(root, tmp_path, run_id, passes=[(1, [])], scenarios=[(1, [])])
    code, data, err = _checkpoint(root, home, run_id)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    assert "- the scenario review converged (clean): 1 pass, 1 round used" \
        in packet.splitlines(), packet


def test_a_scenario_loop_at_its_cap_closes_with_the_cap_and_the_count(tmp_path):
    """(7) The bound: the scenario loop blocked at its cap closes at the
    specification, the summary naming the cap and the count and each of its
    findings as its walled key — as fix-spec-close-packet's landed test pins
    it."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    _stored(root, tmp_path, run_id, passes=[(1, [])],
            scenarios=[(1, [_hidden()]), (2, [_hidden()]), (3, [_hidden()])])
    code, data, err = _checkpoint(root, home, run_id)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    assert packet.splitlines()[2] == ("the specification's review stopped at "
                                      "its cap with 1 finding open"), packet
    _no_scenario_finding_in_clear(root, CYCLE, packet, json.dumps(data, default=str))


def test_no_scenario_pass_and_no_hidden_scenario_closes_as_today(tmp_path):
    """(7) The bound: a scenario loop with no pass and no hidden scenario in
    the project closes as on the base — a loop that is not owed its end
    judges nothing."""
    home = tmp_path
    root = _spec_root(tmp_path)
    answer = _survey(root, home)
    run_id = answer["run_id"]
    _stored(root, tmp_path, run_id, passes=[(1, [])])
    code, data, err = _checkpoint(root, home, run_id)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    assert "the specification is ready to approve" in data.get(
        "decisions", [{}])[0].get("summary", ""), data


def test_a_read_fault_of_the_uncounted_records_is_named_and_still_holds(
        tmp_path, monkeypatch):
    """(7) The bound: a fault of the scenario loop's read where a line is
    printed is named in the hold — and the close still holds, the decision
    not opening. The walled set is read only where a finding is printed, so
    the fault is the uncounted records' read (s17's own world, where the
    close's packet read faults, is the landed
    test_a_fault_of_the_read_is_loud_and_the_decision_opens)."""
    from vsdd.state import gate_evidence
    from vsdd.state import verdicts
    from vsdd.state.store import StoreCorrupt

    root = _spec_root(tmp_path)
    monkeypatch.setitem(gate_evidence._REGISTERED, "spec", _passing)
    key = spp.caller_key(root)
    code, out, err = spp.vsdd(root, "survey", "spec", "--json", key=key,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    run_id = _answer(out)["run_id"]
    _stored(root, tmp_path, run_id, passes=[(1, [])],
            scenarios=[(1, [_hidden()]), (2, [_hidden()])])

    def broken(project, subject, *, workflow="story"):
        raise StoreCorrupt("corrupt", "the step record does not parse")

    monkeypatch.setattr(verdicts, "rebuilt", broken)
    code, out, err = spp.vsdd(root, "checkpoint", "spec", "--run", run_id,
                              "--json", key=key, tmp=tmp_path)
    data = _answer(out)
    assert code == 1, (data, err)
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review verdict is failed (no_result)" in data["error"], data
    assert "cannot be read" in data["error"], data


def test_a_hidden_scenario_with_no_scenario_pass_holds(tmp_path):
    """(8) The specification holds hidden scenarios and the scenario loop has
    no pass on record: the close holds — the loop is owed its end by the
    scenario files the gate answers. RED ON THE BASE: the unit closed 'ready
    to approve'. The hold says the loop has no pass on record and the count
    against the cap."""
    root, home, code, data = _held_world(tmp_path, scenarios=(), hidden=True,
                                         outcome=("--outcome", "failed"))
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review has no pass on record" in data["error"], data
    assert "rounds used 0 of the cap 3" in data["error"], data


# --------------------------------------------------------- the feature -----


def _feature_world(tmp_path, *, scen_findings, scen_passes, outcome=(),
                   scen_blocked=(), hidden=False):
    """The feature frame's standard route in the landed arrangement of
    tests/unit/test_wf_feature_close.py: the unit's own loop converged in
    one clean pass, the scenario loop carrying ``scen_findings`` in
    ``scen_passes`` passes, the blocked scenario-reviewer records of
    ``scen_blocked`` beside them and, with ``hidden``, a hidden scenario
    file written before the checkpoint. Answers
    ``(root, home, code, answer, cycle)``."""
    from tests.unit.importer_layouts import legacy_project, run_import
    from tests.unit import test_wf_feature_close as wfc
    from tests.unit.survey_plan_project import caller_key, encode

    home = tmp_path
    root = legacy_project(tmp_path, "flat-slugs")
    wfc._add_legacy_domain(root)
    code, data = run_import(root)
    assert code == 0, data
    key = caller_key(root, session=wfc.SESSION)
    code, out, err = wfc._vsdd(root, key, "survey", "feature", "--request-uri",
                               encode("The change"), "--intent", "feature",
                               "--wait", "540", "--json", home=home)
    assert code == 0, (code, err, out[:400])
    answer = _answer(out)
    run_id, cycle = answer["run_id"], answer["cycle"]
    delta = tmp_path / "delta.json"
    delta.write_text(json.dumps({"intent": "feature", "severity": "medium",
                                 "contracts_changed": ["BC-1.02.003"],
                                 "contracts_added": [], "modules": ["auth"],
                                 "critical_modules": [], "cross_repo": [],
                                 "ui": False, "files_estimate": 4}),
                     encoding="utf-8")
    code, out, err = wfc._vsdd(root, key, "feature", "route", "--run", run_id,
                               "--delta-file", str(delta), "--wait", "540",
                               "--json", home=home)
    assert code == 0 and _answer(out)["route"] == "standard", (out, err)
    code, out, err = wfc._vsdd(root, key, "gate", "spec", "--cycle", cycle,
                               "--wait", "540", "--json", home=home)
    assert code == 0, (err, out[:400])
    check = _answer(out)
    live_items = [one for part in ("product", "architecture", "ux")
                  for one in ((check.get("metrics") or {}).get("items") or {}).get(part, [])
                  if isinstance(one, str)]
    live_sha = str(check.get("sha", ""))
    from tests.hooks.origin_steps import SHIPPED_ROW, session as origin_session
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env

    from vsdd.hooks.model import RuleEntry

    row = RuleEntry(id="step-results",
                    on=(("PreToolUse", ("StructuredOutput",)),), kind="gate",
                    fail="closed", locked=True, rewrites=True,
                    summary="the step-results row of the round's world")
    session_keys = origin_session(tmp_path, root, session_id=wfc.SESSION,
                                  agent_id="agent-close", run=run_id)
    dumped = wfc._dump_stdfresh()

    def send(record, agent_type):
        payload = {"hook_event_name": "PreToolUse",
                   "tool_name": "StructuredOutput", "session_id": wfc.SESSION,
                   "agent_type": agent_type, "agent_id": "agent-close",
                   "cwd": str(root), "tool_input": record}
        payload.update(session_keys)
        rcode, rout, rerr = run_hook(payload, "gate", entries=(SHIPPED_ROW, row),
                                     env=base_env(root))
        assert rcode == 0, (record["step"]["name"], rout[:400], rerr[:200])

    for call in dumped["calls"]:
        result = call["result"] or {}
        if not result.get("step") or result["step"].get("workflow") != "feature":
            continue
        record = json.loads(json.dumps(result))
        record["step"]["run"] = run_id
        name = str(record["step"]["name"])
        record["gates"] = []
        if record["step"]["subject"] == "scenarios" and name.startswith("review-"):
            continue  # the scenario loop's records are this world's own
        if record["step"]["subject"] == "" and name.startswith("review-"):
            record["data"]["coverage"] = [
                {"item": one, "state": "checked", "note": "shown"}
                for one in live_items]
            record["data"]["reviewed_sha"] = live_sha
            record["head"] = live_sha
            record["data"]["findings"] = []
            send(record, call["agent_type"])
            continue
        send(record, call["agent_type"])
    scen_coverage = [{"item": one, "state": "checked", "note": "shown"}
                     for one in live_items]
    stored_scen = []
    for call in dumped["calls"]:
        result = call["result"] or {}
        step = result.get("step") or {}
        if step.get("workflow") == "feature" and step.get("subject") == "scenarios" \
                and str(step.get("name", "")).startswith("review-"):
            stored_scen.append(json.loads(json.dumps(result)))
            break
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_store

    head = head_sha(root)
    for pass_ in range(1, scen_passes + 1):
        record = json.loads(json.dumps(stored_scen[0])) if stored_scen else {
            "step": {"name": "review-scenarios-l1-p1", "workflow": "feature",
                     "subject": "scenarios", "method": "review-scenarios",
                     "loop": 1, "attempt": 1}}
        record["step"]["run"] = run_id
        record["step"]["pass"] = pass_
        record["step"]["name"] = str(record["step"]["name"]).replace(
            "-p1", f"-p{pass_}")
        record["status"] = "done"
        record["summary"] = ""
        record["head"] = head
        record["artifacts"] = []
        record["gates"] = []
        record["data"] = {"reviewed_sha": head,
                          "findings": list(scen_findings),
                          "claim_checks": [], "coverage": scen_coverage}
        steps_store.store_step(root, record, "vsdd-factory:scenario-reviewer",
                               head)
    for record in scen_blocked:
        record = json.loads(json.dumps(record))
        record["step"]["run"] = run_id
        record["head"] = head
        steps_store.store_step(root, record, "vsdd-factory:scenario-reviewer",
                               head)
    if hidden:
        # before the checkpoint, as the measure's world does: the holdout
        # file is the evidence that a scenario review is owed
        place = root / ".factory" / "holdout" / "HS-001.md"
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text("---\nid: HS-001\ntitle: a hidden scenario\n---\n# HS-001\n\n"
                         "Given a list, the median is its middle value.\n",
                         encoding="utf-8")
    code, out, err = wfc._vsdd(root, key, "checkpoint", "feature", "--run",
                               run_id, *outcome, "--json", home=home)
    assert out.strip(), (code, err)
    return root, home, code, _answer(out), cycle


def test_feature_scenario_loop_failed_holds(tmp_path):
    """(9) RED ON THE BASE e531b553: the feature frame's standard route, the
    unit's own loop converged, the scenario loop at two passes with one high
    finding, ``--outcome failed``: the checkpoint closed with the ``spec``
    decision, 'the specification is ready to approve'. It holds, as the
    specification's does: exit 1, status ``failed``, no decision."""
    root, home, code, data, cycle = _feature_world(
        tmp_path, scen_findings=[_hidden()], scen_passes=2,
        outcome=("--outcome", "failed"))
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review verdict is failed (no_result)" in data["error"], data
    assert _decision_files(root, cycle) == [], _decision_files(root, cycle)


def test_feature_scenario_loop_capped_closes_as_today(tmp_path):
    """(9) The bound: the feature frame's scenario loop blocked at its cap
    closes with the ``spec`` decision, as on the base. The frame's packet is
    fix-feature-close-packet's, which lies under this round since the sync:
    the summary names the cap and its count, the scenario loop's line stands
    with its counts and the finding stands behind the wall; this round's row
    judges the close, and no scenario finding stands in clear."""
    root, home, code, data, cycle = _feature_world(
        tmp_path, scen_findings=[_hidden()], scen_passes=3)
    assert code == 0, data
    assert [row["id"] for row in data["decisions"]] == ["spec"], data
    packet = (root / ".factory" / "cycles" / cycle / "decisions"
              / "spec.md").read_text(encoding="utf-8")
    from vsdd.state.verdicts import walled_key

    lines = packet.splitlines()
    assert lines[2] == ("the specification's review stopped at its cap with "
                        "1 finding open"), packet
    assert "- the scenario review blocked (cap): 3 passes, 3 rounds used" \
        in lines, packet
    assert (f"- blocking: {walled_key(HID)} (high): details are inside the "
            "holdout wall") in lines, packet
    assert "the specification is ready to approve" not in packet, packet
    _no_scenario_finding_in_clear(root, cycle, packet, json.dumps(data, default=str),
                                  workflow="feature")


def test_feature_scenario_reviewer_blocked_opens_blocked_at_once(tmp_path):
    """(9) The feature frame's second hold reason: a blocked scenario
    reviewer's record (workflow ``feature``, subject ``scenarios``, kind
    ``reviewer_blocked``) opens ``blocked.feature`` at once — exit 1, status
    ``blocked``, the summary 'the scenario review: a reviewer returned
    blocked', the hold 'the scenario review verdict holds
    (reviewer_blocked)'. The reason the reviewer blocked with names the
    scenario it could not review; the packet prints the wall's line in its
    place (C1-2), no scenario path in clear. Measured behaving on the
    landed arrangement; the break is the feature row of REVIEW_LOOPS
    dropped."""
    root, home, code, data, cycle = _feature_world(
        tmp_path, scen_findings=[_hidden()], scen_passes=1,
        scen_blocked=[_scenario_blocked_record(
            "R", "", pass_=2, workflow="feature", reason=BLOCKED_REASON)])
    assert code == 1, data
    assert data["status"] == "blocked", data
    assert [row["id"] for row in data["decisions"]] == ["blocked.feature"], data
    assert data["decisions"][0]["summary"] == ("the scenario review: a reviewer "
                                               "returned blocked"), data
    assert "the scenario review verdict holds (reviewer_blocked)" in data["error"], data
    packet = (root / ".factory" / "cycles" / cycle / "decisions"
              / "blocked.feature.md").read_text(encoding="utf-8")
    assert "- the step's whole reason: details are inside the holdout wall" \
        in packet, packet
    for secret in ("HS-001", ".factory/holdout", "median of [1, 2]"):
        assert secret not in packet, (secret, packet)
    _no_scenario_finding_in_clear(root, cycle, packet, json.dumps(data, default=str),
                                  workflow="feature")


def test_feature_hidden_scenario_with_no_scenario_pass_holds(tmp_path):
    """(9) The feature frame's third hold reason: a hidden scenario in the
    project and no scenario pass on record — the loop is owed its end by
    the scenario files the gate answers, and the close holds under
    ``--outcome failed`` with 'the scenario review has no pass on record'
    and 'rounds used 0 of the cap 3'. Measured behaving on the landed
    arrangement; the break is the feature row of REVIEW_LOOPS dropped."""
    root, home, code, data, cycle = _feature_world(
        tmp_path, scen_findings=[], scen_passes=0, hidden=True,
        outcome=("--outcome", "failed"))
    assert code == 1, data
    assert data["status"] == "failed", data
    assert [row["id"] for row in data["decisions"]] == [], data
    assert "the scenario review has no pass on record" in data["error"], data
    assert "rounds used 0 of the cap 3" in data["error"], data
    _no_scenario_finding_in_clear(root, cycle, json.dumps(data, default=str),
                                  workflow="feature")


def test_feature_fast_route_is_judged_by_no_verdict_row():
    """(9) The bound: a fast-route feature closes with no decision and is
    judged by no verdict row — the review verdict row returns before it
    judges, and the stages row's review is the own loop's alone, as on the
    base. The stub answers the scenario loop as ``failed`` so the test
    reaches the fast-route guard of ``_other_loops``
    (fix-spec-closes-on-failed-scenarios-C1-3): without the guard the
    stages row's ``review`` is not done and this test is red."""
    from types import SimpleNamespace

    from vsdd.state import verdicts
    from vsdd.state.surveys import feature, row_stages

    def reading(project, subject, *, workflow="story", waivers_from=""):
        base = {"perimeter": "spec", "subject": subject, "head": "h0",
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}
        if subject == "scenarios":
            return {**base, "passes": 1, "rounds_used": 1, "outcome": "failed",
                    "reason": "no_result", "blocking": []}
        return {**base, "passes": 1, "rounds_used": 1, "outcome": "converged",
                "reason": "clean", "blocking": []}

    original = verdicts.verdict
    verdicts.verdict = reading
    module = SimpleNamespace(decision_kind=lambda ctx: "")
    try:
        hold_ctx = SimpleNamespace(frame=feature.FRAME, subject="", run_id="r-x",
                                   root=Path("/tmp"), cycle="c-1", module=module,
                                   hold=[], opened=[], errors=[])
        row_stages._review_verdict(hold_ctx)
        assert hold_ctx.hold == [], hold_ctx.hold
        assert hold_ctx.opened == [], hold_ctx.opened
        stages_ctx = SimpleNamespace(frame=feature.FRAME, subject="",
                                     run_id="r-x", root=Path("/tmp"),
                                     measured={}, module=module, errors=[])
        row_stages._stages_row(stages_ctx)
        assert stages_ctx.measured.get("done") == ["review"], stages_ctx.measured
    finally:
        verdicts.verdict = original


# ----------------------------------------------- the packet's summary ------


def test_the_summary_names_the_cap_first_and_the_unsettled_loop_beside_it(tmp_path):
    """(10) fix-spec-close-packet-C2-1: where one loop stopped at its cap
    and another ended neither way, the summary names the cap and the count
    of the blocking findings of every loop stopped at its cap, and each loop
    that ended neither way beside it, after a semicolon. RED ON THE BASE:
    the summary named the unsettled loop alone and dropped the cap."""
    from types import SimpleNamespace

    from vsdd.state import verdicts
    from vsdd.state.surveys import spec as spec_frame
    from vsdd.state.surveys.packet import close_review

    root = spp.make(tmp_path)

    def standing(project, subject, *, workflow="story", waivers_from=""):
        base = {"perimeter": "spec", "subject": subject, "head": "h0",
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}
        if subject == "scenarios":
            return {**base, "passes": 2, "rounds_used": 2, "outcome": "failed",
                    "reason": "no_result",
                    "blocking": [{"key": HID, "severity": "high",
                                  "title": HID_TITLE}]}
        return {**base, "passes": 3, "rounds_used": 3, "outcome": "blocked",
                "reason": "cap",
                "blocking": [{"key": ITER, "severity": "high",
                              "title": ITER_TITLE},
                             {"key": CLAIM, "severity": "high",
                              "title": CLAIM_TITLE}]}

    def rebuilt(project, subject, *, workflow="story"):
        return {"walled": [HID] if subject == "scenarios" else []}

    original_verdict, original_rebuilt = verdicts.verdict, verdicts.rebuilt
    verdicts.verdict, verdicts.rebuilt = standing, rebuilt
    try:
        ctx = SimpleNamespace(root=root, subject="", errors=[],
                              frame=spec_frame.FRAME)
        summary, lines = close_review(ctx, "the specification")
    finally:
        verdicts.verdict, verdicts.rebuilt = original_verdict, original_rebuilt
    assert summary == ("the specification's review stopped at its cap with "
                       "2 findings open; the specification's scenario review "
                       "ended failed (no_result) with 1 finding open"), summary
    assert ctx.errors == [], ctx.errors


def test_the_summary_without_a_cap_is_the_unsettled_loop_alone(tmp_path):
    """(10) The bound: where no loop stopped at its cap, the summary is the
    loop that ended neither way, word for word as on the base."""
    from types import SimpleNamespace

    from vsdd.state import verdicts
    from vsdd.state.surveys import spec as spec_frame
    from vsdd.state.surveys.packet import close_review

    root = spp.make(tmp_path)

    def standing(project, subject, *, workflow="story", waivers_from=""):
        base = {"perimeter": "spec", "subject": subject, "head": "h0",
                "advisory": [], "deferred": [], "dismissed": [],
                "coverage_missing": []}
        if subject == "scenarios":
            return {**base, "passes": 2, "rounds_used": 2, "outcome": "failed",
                    "reason": "no_result",
                    "blocking": [{"key": HID, "severity": "high",
                                  "title": HID_TITLE}]}
        return {**base, "passes": 1, "rounds_used": 1, "outcome": "converged",
                "reason": "clean", "blocking": []}

    def rebuilt(project, subject, *, workflow="story"):
        return {"walled": [HID] if subject == "scenarios" else []}

    original_verdict, original_rebuilt = verdicts.verdict, verdicts.rebuilt
    verdicts.verdict, verdicts.rebuilt = standing, rebuilt
    try:
        ctx = SimpleNamespace(root=root, subject="", errors=[],
                              frame=spec_frame.FRAME)
        summary, _lines = close_review(ctx, "the specification")
    finally:
        verdicts.verdict, verdicts.rebuilt = original_verdict, original_rebuilt
    assert summary == ("the specification's scenario review ended failed "
                       "(no_result) with 1 finding open"), summary
