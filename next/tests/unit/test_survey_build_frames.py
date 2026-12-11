"""The frames ``wave``, ``verify``, ``release`` and ``maintain`` (plan
widen/wave-3/survey-build.md 7, ``fr``): rows 2, 4 to 6 and 15, the closes
of 3.2, the remedies, and 5.1's inputs. Every ``vsdd`` call runs with HOME
outside the project; every answer is the parsed JSON object.
"""

from __future__ import annotations

import json

import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import survey_plan_project as spp
from tests.unit.survey_plan_project import caller_key, probe_row

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE
WAVE = "w1"


def _prepare(tmp_path, *, waves=(WAVE,), admit=True):
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {name: [STORY] for name in waves})
    if admit:
        sbp.admit(root, CYCLE, STORY)
    return root


def _survey(root, workflow, *extra, key=None):
    code, out, err = sbp.vsdd(root, "survey", workflow, *extra, "--json",
                              key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, workflow, run_id, *extra, key=None):
    code, out, err = sbp.vsdd(root, "checkpoint", workflow, "--run", run_id,
                              *extra, "--json", key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def test_wave_surveys_and_reports_units(tmp_path, monkeypatch):
    """Row 2: ``survey wave`` lists the wave's open units; the frame keys
    name the wave; an unknown ``--subject`` is the dispatcher's refusal."""
    root = _prepare(tmp_path)
    code, data, err = _survey(root, "wave")
    assert code == 0, err
    assert data["workflow"] == "wave"
    assert data["subject"] == WAVE
    assert data["config"]["frame"] == {"wave": WAVE, "repo": "", "fix_stories": []}
    assert [unit["id"] for unit in data["units"]] == [STORY]

    code, _out, err = _survey(root, "wave", "--subject", "w-99")
    assert code == 2
    assert "not a wave of the plan closure" in err


def test_wave_close(tmp_path, monkeypatch):
    """The close: every listed story delivered or descoped, the last round
    passed at the integration head, the verdict converged there; a failed
    round leaves the wave open (fr::wave_close)."""
    from vsdd.gates import gate_wave
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.cycles import closure_read

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    sbp.integration_tree(root, head)
    rounds = [{"run": "r-1", "round": 1, "sha": head, "passed": True,
               "findings": [], "needs": {}, "batches": 1, "holdout": {},
               "proven": []}]
    monkeypatch.setattr(gate_wave, "review_rounds", lambda project, subject: rounds,
                        raising=False)
    verdict = {"perimeter": "wave", "subject": WAVE, "head": head, "passes": 1,
               "rounds_used": 1, "outcome": "converged", "reason": "clean",
               "blocking": [], "advisory": [], "deferred": [], "dismissed": [],
               "coverage_missing": []}
    real_verdict = verdicts_mod.verdict
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story": verdict
        if workflow == "wave" else real_verdict(
            project, subject, workflow=workflow))
    closure_form = dict(verdict, head=verdict["head"], patch_id="", passes=1,
                        rounds_used=1, advisory=0, dismissed=0, waived=0)
    real_summary = verdicts_mod.summary
    monkeypatch.setattr(verdicts_mod, "summary",
                        lambda project, subject, workflow="story": closure_form
                        if workflow == "wave" else real_summary(
                            project, subject, workflow=workflow),
                        raising=False)
    sbp.deliver(root, CYCLE, STORY)
    code, survey, err = _survey(root, "wave")
    assert code == 0, err
    code, data, err = _checkpoint(root, "wave", survey["run_id"])
    assert data["status"] in ("done", "needs_human"), data
    closure = closure_read(root, CYCLE, "wave", WAVE) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("verdict", {}).get("outcome") == "converged"

    # a failed round holds the close
    rounds[0]["passed"] = False
    sbp.wave_closed(root, WAVE, closed=False)
    code, survey, err = _survey(root, "wave")
    code, data, err = _checkpoint(root, "wave", survey["run_id"])
    closure = closure_read(root, CYCLE, "wave", WAVE) or {}
    assert closure.get("state") != "closed"


def test_verify_close_opens_release_decision(tmp_path, monkeypatch):
    """Row 4: ``survey verify``/``checkpoint verify``; the close opens
    decision ``release`` with the ref and the commit as its digest."""
    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    head = sbp.head_of(root)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": head, "base": "",
        "route": "standard", "required": (), "checks": {}, "out_of_date": [],
        "complete": True, "proven": ["prop-1"], "flaky": [],
    })
    from vsdd.state import verdicts as verdicts_mod

    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", cycle="": {
            "perimeter": "release", "subject": subject,
            "head": sbp.head_of(root), "passes": 1,
            "rounds_used": 1, "outcome": "converged",
            "reason": "clean", "blocking": [], "advisory": [],
            "deferred": [], "dismissed": [],
            "coverage_missing": []}
        if workflow == "verify" else verdicts_mod.verdict(
            project, subject, workflow=workflow))
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["config"]["frame"]["route"] == "standard"
    assert "adversarial" in data["config"]["frame"]["required"]
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    from vsdd.state.decisions import decision_read

    record = decision_read(root, f"release@{CYCLE}")
    assert record is not None and record["status"] == "open", data
    assert record["ref"].startswith("refs/")
    assert len(record["digest"]) == 40


def test_release_close(tmp_path, monkeypatch):
    """Row 5: with the release closure written and the decision approved,
    the release checkpoint closes the cycle; an unpublished cycle is M8 at
    the close (fr::unpublished, WR-survey-build-5) — the survey runs, the
    checkpoint refuses with the remedy and closes nothing."""
    from vsdd.state.cycles import closure_update, cycle_read
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    code, data, err = _survey(root, "release")
    assert code == 0, err  # the survey runs; the close carries M8
    code, data, err = _checkpoint(root, "release", data["run_id"])
    assert code == 1, data
    assert "not released" in str(data.get("error", "")), data
    assert "/vsdd-factory:release" in data["error"]
    assert cycle_read(root, CYCLE) is not None  # the close stood

    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "1.2.1",
                                                 "tag": "v1.2.1"}))
    code, data, err = _survey(root, "release")
    assert code == 0, err
    assert data["config"]["frame"]["ref"].startswith("refs/")
    code, data, err = _checkpoint(root, "release", data["run_id"])
    assert data["status"] == "done", data
    record = cycle_read(root, CYCLE) or {}
    assert record.get("closed") and record.get("archive_commit"), data


def test_release_close_held_closes_nothing(tmp_path, monkeypatch):
    """A hold (RS P15) stands: the close rule never closes the cycle, and
    ``cycle_close`` does not run (WR-survey-build-5's hold case)."""
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    closure_update = __import__("vsdd.state.cycles", fromlist=["closure_update"])
    closure_update.closure_update(
        root, CYCLE, "release", "",
        lambda record: record.update({"version": "1.2.1", "tag": "v1.2.1"}))

    def hold_it(ctx):
        ctx.hold.append("the hold of the probe")

    with probe_row("checkpoint", "assess", "probe_release_hold", hold_it):
        code, data, err = _survey(root, "release")
        assert code == 0, err
        code, data, err = _checkpoint(root, "release", data["run_id"])
    assert "the hold of the probe" in str(data.get("error", "")), data
    record = cycle_read(root, CYCLE) or {}
    assert record is not None
    assert not record.get("closed"), record  # the cycle is not closed (WR-survey-build-5)


def test_maintain_lock_and_report_only(tmp_path):
    """Row 6: beside an open product cycle maintain runs report-only, no
    lock; with none, it takes the lock."""
    root = _prepare(tmp_path)
    code, data, err = _survey(root, "maintain")
    assert code == 0, err
    assert data["config"]["frame"]["report_only"] is True
    from vsdd.state.locks import lock_entries

    assert lock_entries(root) == []


def test_maintain_close_sweeps(tmp_path, monkeypatch):
    """RS P9 c: the done sweep record closes the run on the record path
    alone — the gate's absence is no fault, so no skip (WR-survey-build-13)
    — the report lands, a critical unfixable finding opens
    ``finding.maintain`` once, and the sweep data drops where the gate
    exists."""
    from vsdd.state import steps as steps_mod
    from vsdd.state.cycles import closure_read
    import shutil

    root = _prepare(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
    # no maintenance cycle open: the standing cycle runs; the record path
    # needs no gate — GS is patched only where the module exists
    calls = {"dropped": []}
    try:
        from vsdd.gates import gate_sweep as GS

        monkeypatch.setattr(GS, "sweep_data", lambda project, run: [],
                            raising=False)
        monkeypatch.setattr(GS, "drop_run",
                            lambda project, run: calls["dropped"].append(run),
                            raising=False)
    except ImportError:
        pass  # gate-sweep is not on the tree: the records stand alone
    code, data, err = _survey(root, "maintain")
    assert code == 0, err
    finding = {  # a whole finding: sweep-data's items are findings (RG3 Q6)
        "key": "dep:danger", "category": "code", "title": "the dependency",
        "severity": "critical", "scope": "unit", "owner": "implementer",
        "location": {"path": "src/main.rs"}, "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
    }
    record = {
        "step": {"run": data["run_id"], "name": "triage", "workflow": "maintain",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done", "summary": "sweep", "head": sbp.head_of(root),
        "artifacts": [], "gates": [],
        "data": {"sweep": "deps", "findings": [finding],
                 "fixable": ["other-key"], "run": data["run_id"],
                 "sha": sbp.head_of(root), "truncated": False},
    }
    steps_mod.store_step(root, record, "clerk", record["head"])
    # a second, three-key audit record — the schema's required keys only
    # (WR-survey-build-13): the audit is measured, so the report omits the
    # not-measured line a six-key reading would add (break: six keys)
    sparse = {
        "step": {"run": data["run_id"], "name": "audit", "workflow": "maintain",
                 "subject": "", "attempt": 1, "method": "tdd"},
        "status": "done", "summary": "audit", "head": sbp.head_of(root),
        "artifacts": [], "gates": [],
        "data": {"sweep": "audit",
                 "findings": [{"key": "audit:ok", "severity": "low",
                               "category": "code", "scope": "unit",
                               "owner": "product-owner",
                               "location": {"path": "x"}, "spec_ref": "",
                               "repro": "", "observed": "o", "expected": "e",
                               "title": "t"}],
                 "fixable": []},
    }
    steps_mod.store_step(root, sparse, "clerk", sparse["head"])
    code, out_data, err = _checkpoint(root, "maintain", data["run_id"])
    assert out_data.get("status") == "needs_human", out_data
    # the answer's decisions hold exactly one finding.maintain row
    # (WR-survey-build-27: the hook-plus-row double shows here, not in the
    # packet files the older count read)
    assert [str(row.get("id", "")) for row in out_data.get("decisions", [])] == [
        "finding.maintain"], out_data.get("decisions")
    from vsdd.state.cycles import cycle_dir as _cycle_dir

    packets = sorted((_cycle_dir(root, "_standing") / "decisions").glob(
        "finding.maintain*.json"))
    assert len(packets) == 1, packets  # one, not two (WR-survey-build-27)
    closure = closure_read(root, "_standing", "maintain", "") or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("report") == [
        "- audit:ok: low: t",
        "- dep:danger: critical: the dependency",
    ], closure  # the audit sweep measured: typed lines, no dict repr
    if calls["dropped"]:  # the gate is on the tree: the run's data dropped
        assert data["run_id"] in calls["dropped"]


def test_the_maintain_close_reads_every_check_of_a_sweep(tmp_path, monkeypatch):
    """widen-survey-build-r3-C1-3: ``GS.sweep_data`` answers one record a
    measured check; the close merges every check's record — the report
    carries both checks' lines (the second check carries a finding) and
    ``finding.maintain`` opens for the critical finding of the first — and
    the data drops with the close (breaks: ``data[-1]`` and ``data[:1]``,
    one check's records alone)."""
    import shutil

    from vsdd.gates import gate_sweep as GS
    from vsdd.state.cycles import closure_read

    root = _prepare(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
    dropped = []
    first = {"sweep": "deps", "run": "r-x", "sha": "0" * 40,
             "truncated": False,
             "findings": [{"key": "dep:danger", "title": "the dependency",
                           "severity": "critical", "category": "code",
                           "scope": "unit", "owner": "implementer",
                           "location": {"path": "src/main.rs"},
                           "spec_ref": "", "repro": "", "observed": "o",
                           "expected": "e"}],
             "fixable": []}
    second = {"sweep": "audit", "run": "r-x", "sha": "0" * 40,
              "truncated": False,
              "findings": [{"key": "audit:ok", "title": "the audit",
                            "severity": "low", "category": "code",
                            "scope": "unit", "owner": "product-owner",
                            "location": {"path": "x"}, "spec_ref": "",
                            "repro": "", "observed": "o", "expected": "e"}],
              "fixable": []}
    monkeypatch.setattr(GS, "sweep_data", lambda project, run: [first, second],
                        raising=False)
    monkeypatch.setattr(GS, "drop_run",
                        lambda project, run: dropped.append(run),
                        raising=False)
    code, data, err = _survey(root, "maintain")
    assert code == 0, err
    code, out_data, err = _checkpoint(root, "maintain", data["run_id"])
    assert out_data.get("status") == "needs_human", out_data
    assert [str(row.get("id", "")) for row in out_data.get("decisions", [])] == [
        "finding.maintain"], out_data.get("decisions")
    closure = closure_read(root, "_standing", "maintain", "") or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("report") == [
        "- dep:danger: critical: the dependency",
        "- audit:ok: low: the audit",
    ], closure
    assert dropped == [data["run_id"]], dropped


def test_maintain_report_only_run_and_checkpoint(tmp_path):
    """WR-survey-build-13: the report-only survey writes a run for the step
    records to name — its ``run_id`` is not empty — and its checkpoint
    closes nothing without sweep records."""
    import shutil

    root = _prepare(tmp_path)
    shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
    code, data, err = _survey(root, "maintain", "--report-only")
    assert code == 0, err
    assert data["config"]["frame"]["report_only"] is True
    run_id = data["run_id"]
    assert run_id, data  # break: the run id reverts to ''
    code, out_data, err = _checkpoint(root, "maintain", run_id)
    assert code == 0, err
    assert out_data["status"] == "partial", out_data
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, "_standing", "maintain", "") or {}
    assert closure.get("state") != "closed", closure


def test_verify_standard_route_closes_on_the_verdict_with_no_gate(
        tmp_path, monkeypatch):
    """FR::verify with no GR state (WR-survey-build-11): on the standard
    route the close is the verdict's alone — the frame's own seams are
    patched, no gate state is read, no skip. The packet names the gate's
    absence, ``proven`` is unwritten, the scope is ``full`` and
    ``first_release`` is read from the empty baseline."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.cycles import closure_read, cycle_dir
    from vsdd.state.decisions import decision_read
    from vsdd.state.surveys import verify as verify_frame

    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    head = sbp.head_of(root)
    monkeypatch.setattr(verify_frame, "_standing",
                        lambda root_, cycle_, head_="": {
                            "ok": False, "error": "the release gate does not "
                                                  "stand",
                            "cycle": cycle_, "sha": head_, "base": "",
                            "route": "standard", "required": (), "checks": {},
                            "out_of_date": [], "complete": False, "proven": [],
                            "flaky": [],
                        }, raising=False)
    monkeypatch.setattr(verify_frame, "_gate_required", lambda route: (),
                        raising=False)
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", cycle="": {
            "perimeter": "release", "subject": subject,
            "head": head, "passes": 1, "rounds_used": 1,
            "outcome": "converged", "reason": "clean",
            "blocking": [], "advisory": [], "deferred": [],
            "dismissed": [], "coverage_missing": [],
        } if workflow == "verify" else verdicts_mod.verdict(
            project, subject, workflow=workflow))
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["scope"] == "full"  # the empty baseline: a first release
    assert data["config"]["frame"]["first_release"] is True
    assert "adversarial" in data["config"]["frame"]["required"]
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    record = decision_read(root, f"release@{CYCLE}")
    assert record is not None and record["status"] == "open", data
    packet = (cycle_dir(root, CYCLE) / "decisions" / "release.md")
    assert "the release gate" in packet.read_text(encoding="utf-8"), data
    closure = closure_read(root, CYCLE, "verify", "") or {}
    assert "proven" not in closure, closure  # 5.1: nothing is proven


def test_remedy_lines_m6_and_m10(tmp_path):
    """FR::remedies: M6's descope line at the story survey, M10's decide
    line at the release survey."""
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  packet="# blocked", reason="environment")
    settle_decision(root, f"blocked.{STORY}@{CYCLE}", "descope", [], "",
                    "sess-x")
    code, data, err = _survey(root, "story", "--subject", STORY)
    assert code == 1
    assert f"story {STORY} was descoped by decision blocked.{STORY}" in (
        str(data.get("error", "")) + err), (data, err)

    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    code, data, err = _survey(root, "release")
    assert code == 1, data
    text = str(data.get("error", "")) + err
    assert f"decision release@{CYCLE}" in text, text
    assert "vsdd decide release" in text and "approve" in text, text


def test_survey_refuses_repo_and_takes_no_lock(tmp_path):
    """FR::refused's ``--repo`` case, the built answer (hub-state's M1): in
    a single project a `--repo` is a usage error naming the project, and no
    lock is taken. At a hub the option is judged by the hub rows
    (test_hub_state_frames.py)."""
    from vsdd.state.locks import lock_entries

    root = _prepare(tmp_path)
    for workflow, extra in (("story", ("--subject", STORY)), ("wave", ())):
        code, _out, err = _survey(root, workflow, "--repo", "other", *extra)
        assert code == 2, (workflow, err)
        assert "--repo other: this project is not a hub" in err, err
    assert lock_entries(root) == []


def test_target_of_by_hand(tmp_path):
    """FR::target (3.5, D3): the hotfix branch made at the tag's commit,
    made again the same; a standard cycle answers ``target_head``; the tag
    gone is ``WorktreeError``; a cycle id that spells no version is the
    typed refusal even beside an old hotfix branch (WR-survey-build-C1-1)."""

    from vsdd.config import load
    from vsdd.state import worktrees

    root = sbp.make(tmp_path)
    hotfix = sbp.open_hotfix(root)
    config = load(root / ".factory" / "factory.toml")
    branch, head = worktrees.target_of(
        root, config, {"kind": "hotfix", "id": hotfix, "baseline": sbp.TAG})
    assert branch == f"hotfix/{sbp.VERSION}"
    assert head == sbp.head_of(root)  # the branch is at the tag's commit
    again = worktrees.target_of(
        root, config, {"kind": "hotfix", "id": hotfix, "baseline": sbp.TAG})
    assert again == (branch, head)  # made again, the same, not moved
    plain = worktrees.target_of(root, config, {"kind": "product", "id": CYCLE})
    assert plain[1] == worktrees.target_head(root, config)[1]

    import subprocess

    subprocess.run(["git", "tag", "-d", sbp.TAG], cwd=root, check=True)
    with pytest.raises(worktrees.WorktreeError):
        worktrees.target_of(root, config,
                            {"kind": "hotfix", "id": hotfix,
                             "baseline": sbp.TAG})

    subprocess.run(["git", "tag", "-a", sbp.TAG, "-m", "again", "HEAD"],
                   cwd=root, check=True)
    subprocess.run(["git", "branch", "hotfix/1.2.0", "HEAD"], cwd=root,
                   check=True)  # an old hotfix branch of another hotfix's
    # a record whose id spells no version is the typed refusal, whatever the
    # baseline tag spells and whoever else's hotfix branch is around
    # (WR-survey-build-C1-1: nothing is guessed)
    with pytest.raises(worktrees.WorktreeError) as typed:
        worktrees.target_of(root, config,
                            {"kind": "hotfix", "id": "c-emergency",
                             "baseline": sbp.TAG})
    assert typed.value.code == "hotfix_id"

    with pytest.raises(worktrees.WorktreeError) as typed:
        worktrees.target_of(root, config,
                            {"kind": "hotfix", "id": "c-emergency",
                             "baseline": ""})
    assert typed.value.code == "hotfix_id"  # no fallback to the sole branch


def test_hotfix_branch_is_tied_to_the_merge_guard_prefix(tmp_path, monkeypatch):
    """FR::prefix_tie (WR-survey-build-22): the branch is spelled from the
    merge guard's constant, once — the constant changed, the branch
    follows (break: the ``hotfix/`` literal)."""
    import vsdd.rules.merge_guard as merge_guard
    from vsdd.state.worktrees import hotfix_branch

    monkeypatch.setattr(merge_guard, "HOTFIX_PREFIX", "hf/", raising=False)
    assert hotfix_branch("hotfix-1.2.1") == "hf/1.2.1"
    try:
        hotfix_branch("hotfix-")
    except ValueError:
        pass
    else:
        raise AssertionError("hotfix- spells no version")


def test_the_projects_path_may_hold_a_space_and_an_accent(tmp_path):
    """WR-survey-build-22: a project under a path with a space and an é
    surveys as any other."""
    from pathlib import Path

    spaced = Path(tmp_path) / "projets é ú"
    spaced.mkdir(parents=True)
    root = sbp.make(spaced)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    code, data, err = _survey(root, "wave")
    assert code == 0, err
    assert [unit["id"] for unit in data["units"]] == [STORY]


def test_wave_finding_grounds_in_the_integration_tree(tmp_path):
    """WR-survey-build-32 (WB-gate-wave-4): a wave step's finding grounds
    against the integration worktree while it is there; gone, the rule
    answers ``tree_unknown`` — never the project root."""
    import shutil
    import subprocess

    from vsdd.rules import step_results
    from vsdd.state import worktrees

    root = _prepare(tmp_path)
    readme = root / "README.md"
    if not readme.exists():
        readme.write_text("the project\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "readme"], cwd=root,
                       check=True)
    sbp.integration_tree(root, sbp.head_of(root))
    result = {"findings": [{"key": "k", "category": "code",
                            "location": {"path": "README.md"}}]}
    def reviewer():
        # co-final-product-409 (ORCH-1581): the rule's grounding takes the
        # call's own context, where it took the agent type: it asks the read
        # walls for this caller before anything of a cited file is read
        from vsdd.hooks.model import Ctx

        payload = {
            "hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
            "session_id": "sess-wave-grounding",
            "agent_type": "vsdd-factory:reviewer", "agent_id": "agent-7",
            "cwd": str(root), "tool_input": result,
        }
        return Ctx(payload, {"VSDD_FACTORY_ROOT": str(root)}, "gate", str(root))

    blocks: list = []
    failing = step_results._grounding(
        root, result, {"workflow": "wave", "subject": ""}, blocks,
        reviewer())
    assert not blocks and not failing, (blocks, failing)

    shutil.rmtree(worktrees.integration_path(root))
    blocks: list = []
    step_results._grounding(root, result, {"workflow": "wave", "subject": ""},
                            blocks, reviewer())
    assert blocks and "tree_unknown" in str(blocks), blocks


def test_a_corrupt_merge_decision_ends_the_checkpoint_loud(tmp_path):
    """FR::corrupt (5.1, WR-survey-build-18): a merge decision record that
    does not parse is the checked end naming it, not a silent 'not open'."""
    from vsdd.state.cycles import cycle_dir
    from vsdd.state.runs import run_admit, run_open

    root = _prepare(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, patch_id="p1")
    path = cycle_dir(root, CYCLE) / "decisions" / f"merge.{STORY}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ oops", encoding="utf-8")
    run = run_open(root, workflow="story", cycle=CYCLE, session="s-1",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    code, data, err = _checkpoint(root, "story", run.get("id", ""))
    assert code == 1, (data, err)
    assert "could not finish" in str(data.get("error", "")), data


def test_corrupt_records_rise_instead_of_reading_as_absent(tmp_path, monkeypatch):
    """FR::corrupt, one case per reader (5.1, WR-survey-build-18): a corrupt
    store record rises to the caller's checked end; only a refusal reads as
    the empty answer. Catching ``StoreError`` fails these."""
    import pytest

    from vsdd.state import decisions as decisions_mod
    from vsdd.state import story_unit, verdicts as verdicts_mod
    from vsdd.state.checkpoint import _merge_open
    from vsdd.state.store import StoreCorrupt, StoreRefused
    from vsdd.state.surveys import packet as packet_mod
    from vsdd.state.surveys import routes as routes_mod
    from vsdd.state.surveys import story as story_frame

    corrupt = StoreCorrupt("step-record", "the file does not parse")
    refused = StoreRefused("unknown", "no such record")
    root = sbp.make(tmp_path)

    def raises(project, *a, **k):
        raise corrupt

    monkeypatch.setattr(decisions_mod, "decision_status", raises, raising=False)
    with pytest.raises(StoreCorrupt):
        _merge_open(root, CYCLE, STORY)
    with pytest.raises(StoreCorrupt):
        routes_mod._release_status(root, CYCLE)
    monkeypatch.setattr(decisions_mod, "decision_status",
                        lambda *a, **k: (_ for _ in ()).throw(refused),
                        raising=False)
    assert _merge_open(root, CYCLE, STORY) is False
    assert routes_mod._release_status(root, CYCLE) == ""

    monkeypatch.setattr(verdicts_mod, "public_verdict", raises, raising=False)
    with pytest.raises(StoreCorrupt):
        story_unit._deferred_findings(root, STORY)
    with pytest.raises(StoreCorrupt):
        story_frame._open_findings(root, STORY)
    with pytest.raises(StoreCorrupt):
        packet_mod._verdict_review(root, "spec", "")
    monkeypatch.setattr(verdicts_mod, "public_verdict",
                        lambda *a, **k: (_ for _ in ()).throw(refused),
                        raising=False)
    assert story_unit._deferred_findings(root, STORY) == []
    assert story_frame._open_findings(root, STORY) == []
    assert packet_mod._verdict_review(root, "spec", "") is None

    monkeypatch.setattr(verdicts_mod, "rebuilt", raises, raising=False)
    with pytest.raises(StoreCorrupt):
        story_frame._expand_waived(root, STORY, ["walled:0123456789ab"])
    monkeypatch.setattr(verdicts_mod, "rebuilt",
                        lambda *a, **k: (_ for _ in ()).throw(refused),
                        raising=False)
    assert story_frame._expand_waived(
        root, STORY, ["walled:0123456789ab"]) == ["walled:0123456789ab"]


def test_corrupt_run_record_ends_the_count_loud(tmp_path, monkeypatch):
    """FR::corrupt, the agent count (5.1, WR-survey-build-18): the count's
    store fault rises; only a refusal is cosmetic."""
    import pytest

    from vsdd.state import runs as runs_mod
    from vsdd.state.surveys import story as story_frame
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.store import StoreCorrupt, StoreRefused

    root = sbp.make(tmp_path)
    ctx = Ctx(root=root, frame=tables()[0]["story"], cycle=CYCLE, subject=STORY,
              run_id="r-x")

    def raises(*a, **k):
        raise StoreCorrupt("run-record", "the run file does not parse")

    monkeypatch.setattr(runs_mod, "run_set", raises, raising=False)
    with pytest.raises(StoreCorrupt):
        story_frame.count_agents(ctx)

    def refuses(*a, **k):
        raise StoreRefused("run_ended", "the run is not live")

    monkeypatch.setattr(runs_mod, "run_set", refuses, raising=False)
    story_frame.count_agents(ctx)  # cosmetic: no raise


def _passing_gate(monkeypatch, name: str) -> None:
    """The registered gate ``name`` measures passing now."""
    from vsdd.state import gate_evidence

    monkeypatch.setitem(gate_evidence._REGISTERED, name,
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True})


def _converged(monkeypatch, want: str, *, subjects=None) -> None:
    """The verdict of ``want`` stands converged for every subject — real
    records' subject included (``''``)."""
    from vsdd.state import verdicts as verdicts_mod

    real = verdicts_mod.verdict

    def fake(project, subject, *, workflow="story", **_waivers):
        if workflow == want and (subjects is None or subject in subjects):
            return {"perimeter": "spec", "subject": subject, "head": "h0",
                    "passes": 1, "rounds_used": 1, "outcome": "converged",
                    "reason": "clean", "blocking": [], "advisory": [],
                    "deferred": [], "dismissed": [], "coverage_missing": []}
        return real(project, subject, workflow=workflow)

    sbp.stand_verdict(monkeypatch, fake)


def test_gated_stages_answer_the_survey_spec(tmp_path, monkeypatch):
    """WR-survey-build-4 (blocker): survey spec with no step record, the
    spec gate measured passing and a converged verdict answers
    ``done == ['checks', 'review', 'scenarios']`` — the gated stage, the
    review and the scenarios stages reach the answer the ``done`` step
    aliased, through the rows that append to the same list."""
    _passing_gate(monkeypatch, "spec")
    _converged(monkeypatch, "spec")
    root = _prepare(tmp_path, admit=False)
    code, data, err = _survey(root, "spec")
    assert code == 0, err
    assert data["done"] == ["checks", "review", "scenarios"], data["done"]


def test_gated_stages_answer_the_survey_plan(tmp_path, monkeypatch):
    """WR-survey-build-4, the plan: ``done == ['schedule', 'review']`` —
    the plan gate measured now, the review by the verdict."""
    _passing_gate(monkeypatch, "plan")
    _converged(monkeypatch, "plan")
    root = _prepare(tmp_path, admit=False)
    code, data, err = _survey(root, "plan")
    assert code == 0, err
    assert data["done"] == ["review", "schedule"], data["done"]


def test_gated_stages_answer_the_survey_ingest(tmp_path, monkeypatch):
    """WR-survey-build-4, the ingest: ``done == ['coverage', 'review']`` —
    the ingest gate measured now with no record behind it, the review by
    the verdict read at the records' subject (WR-wf-ingest-C2-3)."""
    _passing_gate(monkeypatch, "ingest")
    _converged(monkeypatch, "ingest")
    root = _prepare(tmp_path, admit=False)
    code, data, err = _survey(root, "ingest")
    assert code == 0, err
    assert data["done"] == ["coverage", "review"], data["done"]


def test_a_pending_gate_names_no_done_stage_and_holds_the_checkpoint(
        tmp_path, monkeypatch):
    """WR-survey-build-C2-2: a pending gate leaves its stage out of the
    measured done and the checkpoint answers partial naming the gate and
    the retry; an ok-false gate's error is loud (break: the stage added to
    done, the fault dropped)."""
    from vsdd.state import gate_evidence

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "pending", "retry": "vsdd gate"})
    _converged(monkeypatch, "plan")
    root = _prepare(tmp_path, admit=False)
    code, survey, err = _survey(root, "plan")
    assert code == 0, err  # path D: the survey answers the gates' pending
    from vsdd.state.runs import runs_list

    run_id = str(runs_list(root, live=True, workflow="plan")[0].get("id", ""))
    code, data, err = _checkpoint(root, "plan", run_id)
    assert "the plan gate has not answered" in str(data.get("error", "")), data
    assert "`vsdd gate plan`" in str(data.get("error", "")) or "measure it again" in str(
        data.get("error", "")), data  # the retry is named
    assert data["status"] == "partial", data

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": False, "state": "ok", "error": "the suite is red"})
    code, survey, err = _survey(root, "plan")
    assert code == 1, survey  # the survey holds instead: a checked end
    assert "the suite is red" in str(survey.get("error", "")), survey

    # the same reading at the checkpoint: the ok-false gate's error is loud
    from vsdd.state.runs import run_open as _run_open

    failed = _run_open(root, workflow="plan", cycle=CYCLE, session="s-failed",
                       subject="", request="")
    code, data, err = _checkpoint(root, "plan", failed.get("id", ""))
    assert "the suite is red" in str(data.get("error", "")), data


def test_a_standing_direct_clamps_the_wave_counter(tmp_path, monkeypatch):
    """ORCH-40: with a direct settled on ``finding.<W>``, ``survey wave``
    answers the person's note and a ``rounds_used`` of the cap less one;
    without one, ``rounds_used`` is as counted. The same for
    ``finding.verify`` and for a hold of ``release``."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    monkeypatch.setattr(verdicts_mod, "rounds_used",
                        lambda project, subject, workflow="story": 99,
                        raising=False)
    decision_open(root, cycle=CYCLE, kind="finding", subject=WAVE,
                  packet="# finding", reason="cap")
    settle_decision(root, f"finding.{WAVE}@{CYCLE}", "direct", [],
                    "the person's note", "sess-direct")
    code, data, err = _survey(root, "wave")
    assert code == 0, err
    assert data["config"]["revise"]["note"] == "the person's note", data["config"]
    assert data["rounds_used"] == 2, data["rounds_used"]  # the cap (3) less one

    # no direct standing: the counter is as counted
    root2 = _prepare(tmp_path / "none")
    monkeypatch.setattr(verdicts_mod, "rounds_used",
                        lambda project, subject, workflow="story": 99,
                        raising=False)
    code, data, err = _survey(root2, "wave")
    assert code == 0, err
    assert data["rounds_used"] == 99, data["rounds_used"]
    assert data["config"]["revise"] == {}, data["config"]["revise"]


def test_a_standing_direct_clamps_the_verify_counter(tmp_path, monkeypatch):
    """ORCH-40, the verify frame: a direct on ``finding.verify`` and a hold
    of ``release`` each stand — the note rides ``config.revise``, the
    counter is clamped."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    monkeypatch.setattr(verdicts_mod, "rounds_used",
                        lambda project, subject, workflow="story": 99,
                        raising=False)
    decision_open(root, cycle=CYCLE, kind="finding", subject="verify",
                  packet="# finding", reason="cap")
    settle_decision(root, f"finding.verify@{CYCLE}", "direct", [],
                    "the verify note", "sess-direct")
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["config"]["revise"]["note"] == "the verify note", data["config"]
    assert data["rounds_used"] == 2, data["rounds_used"]

    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    import time

    time.sleep(1.1)  # the newest settled revise wins: the hold settles later
    settle_decision(root, f"release@{CYCLE}", "hold", [], "the hold note",
                    "sess-hold")
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["config"]["revise"]["note"] == "the hold note", data["config"]
    assert data["rounds_used"] == 2, data["rounds_used"]


def test_no_frame_step_carries_a_double_registration():
    """WR-survey-build-27: no frame step is served twice. For every frame
    and every ``(table, step)`` key of its steps the module holds no hook of
    that name — the machine runs the frame's step function and then the
    module's ``{table}_{step}`` attribute would run it twice (the maintain
    closure's ``checkpoint_closure = _closure_step`` was such a double: one
    decision, two packets). And no registered row carries the same
    ``(table, step)`` and function as a steps entry of any frame — the row
    would run the step's own function a second time (the ruled restore of
    the rewrite's dropped assertion; break: a ROWS double in a frame other
    than maintain)."""
    from vsdd.state.surveys import FRAMES, tables

    for workflow, frame in FRAMES.items():
        module = frame.module
        for key in (frame.steps or {}):
            hook = getattr(module, f"{key[0]}_{key[1]}", None)
            assert hook is None, (workflow, key, getattr(hook, "__name__", ""))

    _frames, rows = tables()
    step_fns: dict = {}
    for frame in FRAMES.values():
        # every frame's registration is kept: a dict comprehension kept
        # only the last frame's function per key, and a double registered
        # in an earlier frame slipped past (WR-survey-build-27)
        for key, fn in (frame.steps or {}).items():
            step_fns.setdefault((key[0], key[1]), []).append(fn)
    for row in rows:
        assert row.fn not in step_fns.get((row.table, row.after), []), (
            (row.table, row.after), row.name,
            getattr(row.fn, "__name__", ""))


# --------------------------------------------------- widen-survey-build-r3-C1-2 ---
# One test a guard, each through the real survey and checkpoint; the break
# that catches it lives in next/tests/unit/survey_build_breaks.json.


def _wave_close_ready(root, monkeypatch, *, head):
    """The wave's close prepared past the story and the round: the review
    round passed at ``head``, the verdict converged there, the closure
    reads it (test_wave_close's stand-ins)."""
    from vsdd.gates import gate_wave
    from vsdd.state import verdicts as verdicts_mod

    sbp.integration_tree(root, head)
    rounds = [{"run": "r-1", "round": 1, "sha": head, "passed": True,
               "findings": [], "needs": {}, "batches": 1, "holdout": {},
               "proven": []}]
    monkeypatch.setattr(gate_wave, "review_rounds", lambda project, subject: rounds,
                        raising=False)
    verdict = {"perimeter": "wave", "subject": WAVE, "head": head, "passes": 1,
               "rounds_used": 1, "outcome": "converged", "reason": "clean",
               "blocking": [], "advisory": [], "deferred": [], "dismissed": [],
               "coverage_missing": []}
    real_verdict = verdicts_mod.verdict
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story": verdict
        if workflow == "wave" else real_verdict(
            project, subject, workflow=workflow))
    closure_form = dict(verdict, head=verdict["head"], patch_id="", passes=1,
                        rounds_used=1, advisory=0, dismissed=0, waived=0)
    real_summary = verdicts_mod.summary
    monkeypatch.setattr(verdicts_mod, "summary",
                        lambda project, subject, workflow="story": closure_form
                        if workflow == "wave" else real_summary(
                            project, subject, workflow=workflow),
                        raising=False)


def test_the_wave_close_needs_every_listed_story_delivered(tmp_path, monkeypatch):
    """C1-2 guard 1: a listed story undelivered, with a passed round and a
    converged verdict, leaves the wave open."""
    from vsdd.state.cycles import closure_read

    root = _prepare(tmp_path)
    _wave_close_ready(root, monkeypatch, head=sbp.head_of(root))
    code, survey, err = _survey(root, "wave")
    assert code == 0, err
    code, data, err = _checkpoint(root, "wave", survey["run_id"])
    closure = closure_read(root, CYCLE, "wave", WAVE) or {}
    assert closure.get("state") != "closed", closure


def test_the_wave_close_needs_the_round_at_the_integration_head(
        tmp_path, monkeypatch):
    """C1-2 guard 2: the last round's sha other than the integration head
    leaves the wave open, the delivered story notwithstanding."""
    import subprocess
    from vsdd.state.cycles import closure_read

    root = _prepare(tmp_path)
    head = sbp.head_of(root)
    _wave_close_ready(root, monkeypatch, head=head)
    sbp.deliver(root, CYCLE, STORY)
    # the integration branch advances after the round it must answer to
    subprocess.run(["git", "commit", "--allow-empty", "-qm", "advance"],
                   cwd=str(root), check=True, capture_output=True,
                   env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
                        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"})
    assert sbp.head_of(root) != head
    sbp.integration_tree(root, sbp.head_of(root))
    code, survey, err = _survey(root, "wave")
    assert code == 0, err
    code, data, err = _checkpoint(root, "wave", survey["run_id"])
    closure = closure_read(root, CYCLE, "wave", WAVE) or {}
    assert closure.get("state") != "closed", closure


def test_the_verify_close_holds_on_a_verdict_at_another_head(
        tmp_path, monkeypatch):
    """C1-2 guard 3: a converged verdict at another head opens no release
    decision, and the hold names the commit."""
    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": sbp.head_of(root),
        "base": "", "route": "standard", "required": (), "checks": {},
        "complete": True, "proven": ["prop-1"], "flaky": [],
    })
    from vsdd.state import verdicts as verdicts_mod

    other = "0" * 40
    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", cycle="": {
            "perimeter": "release", "subject": subject,
            "head": other, "passes": 1,
            "rounds_used": 1, "outcome": "converged",
            "reason": "clean", "blocking": [], "advisory": [],
            "deferred": [], "dismissed": [],
            "coverage_missing": []}
        if workflow == "verify" else verdicts_mod.verdict(
            project, subject, workflow=workflow))
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    from vsdd.state.decisions import decisions_list

    assert other[:12] in str(data.get("error", "")), data
    opened = [qualified for qualified, _record in decisions_list(root, kind="release")]
    assert not opened, opened


def test_the_release_close_needs_version_and_tag(tmp_path, monkeypatch):
    """C1-2 guard 4: a release closure with the version and no tag answers
    M8 and the cycle stays open."""
    from vsdd.state.cycles import closure_update, cycle_read
    from vsdd.state.decisions import decision_open, settle_decision

    root = _prepare(tmp_path)
    decision_open(root, cycle=CYCLE, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-x")
    closure_update(root, CYCLE, "release", "",
                   lambda record: record.update({"version": "1.2.1"}))
    code, data, err = _survey(root, "release")
    assert code == 0, err
    code, data, err = _checkpoint(root, "release", data["run_id"])
    assert code == 1, data
    assert "not released" in str(data.get("error", "")), data
    assert cycle_read(root, CYCLE) is not None
    assert not (cycle_read(root, CYCLE) or {}).get("closed"), data


def test_the_spec_survey_reviews_by_the_verdict(tmp_path, monkeypatch):
    """C1-2 guard 5: a survey over a verdict that does not close — the
    stored plan review pass accounts for no item — answers no ``review``
    in done; a resume that skipped the unsettled review would be wrong."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod
    from vsdd.state.runs import run_end, run_open

    _passing_gate(monkeypatch, "plan")
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="plan", cycle=CYCLE, session="s-blocked",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "plan",
                     "name": name, "subject": "", "method": "review-stories",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    run_end(root, run.get("id", ""))
    code, data, err = _survey(root, "plan")
    assert code == 0, err
    assert "schedule" in data["done"], data["done"]
    assert "review" not in data["done"], data["done"]


def test_the_wave_units_read_the_story_merge_decisions(tmp_path, monkeypatch):
    """C1-2 guard 6: survey wave over a story whose ``merge.<s>`` is stored
    rejected descopes it, and a story with an open ``merge.<s>`` reports it
    as blocking — the unit's decisions read ``merge`` among their kinds."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_open

    root = _prepare(tmp_path / "rejected")
    from vsdd.state.decisions import decision_open as _open

    _open(root, cycle=CYCLE, kind="merge", subject=STORY,
          packet="# the merge")
    story_progress.decide(root, f"merge.{STORY}", "reject", [], "",
                          session="sess-x")
    code, survey, err = _survey(root, "wave")
    assert code == 0, err
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("descoped") == f"merge.{STORY}@{CYCLE}", closure

    root = _prepare(tmp_path / "open")
    decision_open(root, cycle=CYCLE, kind="merge", subject=STORY,
                  packet="# the merge")
    code, survey, err = _survey(root, "wave")
    assert code == 0, err
    units = [unit for unit in survey["units"] if unit["id"] == STORY]
    assert units, survey["units"]
    assert units[0]["blocked"] == {"kind": "merge",
                                   "decision": f"merge.{STORY}",
                                   "open": True}, units[0]["blocked"]


def test_reference_close_needs_the_disposition_too(tmp_path):
    """WR-wf-ingest-C1-1: a reference ingest closes only when done holds
    both ``port-analysis`` and ``disposition`` — port-analysis alone
    answers partial (break: the rule on port-analysis alone). The context
    carries a real single project's root, as every real close's context
    does: the close asks the frame's mode, which reads the project's own
    configuration (ORCH-903, way (A)), and there a subject names a
    reference."""
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.ingest import close_rule

    frame = tables()[0]["ingest"]
    ctx = Ctx(root=spp.make(tmp_path), frame=frame, cycle=CYCLE,
              subject="acme", run_id="r-x")
    ctx.measured = {"done": ["port-analysis"]}
    assert close_rule(ctx) is False  # the disposition is owed
    ctx.measured = {"done": ["port-analysis", "disposition"]}
    assert close_rule(ctx) is True


def _store_ingest_record(root, run_id, head, name) -> None:
    """One done ingest record, stored straight through the real store — the
    seam test's arrangement, for the reference run's two stage records."""
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {"step": {"run": run_id, "workflow": "ingest", "name": name, "subject": "",
                  "method": name, "attempt": 1},
         "status": "done", "summary": "", "head": head,
         "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head,
    )


def _reference_ready(tmp_path, *, session: str):
    """The survey-plan fixture with a real clone under ``.reference/`` and
    the reference run opened by the real survey with --wait 60, as the seam
    test arranges it (a wait-less survey answers the gates' pending object
    with no run id)."""
    import subprocess

    root = spp.make(tmp_path)
    key = spp.caller_key(root, session=session)
    subprocess.run(
        ["git", "-C", str(root), "worktree", "add", ".reference/libfoo", "HEAD"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    code, out, err = spp.vsdd(
        root, "survey", "ingest", "--subject", "libfoo", "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real reference survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True and survey["run_id"], survey
    return root, key, survey


def test_reference_run_with_both_stages_closes(tmp_path):
    """ORCH-173: the review verdict does not judge a reference ingest — the
    frame ``ingest`` with a subject runs no review (the workflow's
    ``review`` row has modes ``['project']`` only) and closes with no
    decision (D8) — so a reference run whose two stages are stored done
    closes through the real checkpoint: exit 0, ``done``, no decision, the
    run's unit closed. On the base this close was held for ever with the
    review verdict's sentence, for a review no reference run has."""
    root, key, survey = _reference_ready(tmp_path, session="ingest-ref-done")
    run_id, head = survey["run_id"], survey.get("head") or ""
    _store_ingest_record(root, run_id, head, "port-analysis")
    _store_ingest_record(root, run_id, head, "disposition")

    code, out, err = spp.vsdd(
        root, "checkpoint", "ingest", "--run", run_id, "--wait", "60", "--json",
        key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True and closed["error"] == "", closed
    assert closed["status"] == "done", closed
    assert closed["decisions"] == [], closed  # D8: no decision for a subject
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, survey["cycle"], "ingest", "libfoo") or {}
    assert closure.get("state") == "closed", closure


def test_reference_run_with_port_analysis_alone_is_partial(tmp_path):
    """ORCH-173: with port-analysis alone the disposition is owed, and the
    reference run stays open — ``partial`` at exit 0, with no word of the
    review verdict in the answer (the row does not judge a run that has no
    review; on the base the held sentence stood here too)."""
    root, key, survey = _reference_ready(tmp_path, session="ingest-ref-part")
    _store_ingest_record(root, survey["run_id"], survey.get("head") or "",
                         "port-analysis")

    code, out, err = spp.vsdd(
        root, "checkpoint", "ingest", "--run", survey["run_id"], "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real checkpoint failed: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is True, closed
    assert closed["status"] == "partial", closed
    assert "review verdict" not in str(closed.get("error", "")), closed


def test_project_ingest_without_counted_pass_is_held(tmp_path):
    """ORCH-173, the hold not weakened: a PROJECT ingest with no counted
    pass is still held by the review verdict — exit 1 with the
    ``no_result`` sentence, ``partial`` (the seam test's
    ``test_seam_survey`` holds the same word on the project form)."""
    root = spp.make(tmp_path)
    key = spp.caller_key(root, session="ingest-prj-hold")
    code, out, err = spp.vsdd(
        root, "survey", "ingest", "--guidance-uri", "read%20the%20codebase",
        "--wait", "60", "--json", key=key, tmp=tmp_path,
    )
    assert code == 0, f"the real survey failed: {out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True and survey["run_id"], survey

    code, out, err = spp.vsdd(
        root, "checkpoint", "ingest", "--run", survey["run_id"], "--wait", "60",
        "--json", key=key, tmp=tmp_path,
    )
    assert code == 1, f"the held checkpoint answered: {out}\n{err}"
    closed = json.loads(out)
    assert closed["ok"] is False, closed
    assert "the review verdict is failed (no_result)" in closed["error"], closed
    assert closed["status"] == "partial", closed


def test_stages_measures_the_gated_stage_without_a_record(tmp_path, monkeypatch):
    """Promise 7 (WR-wf-ingest-C2-3 a): the built-in done measures each of
    the frame's gated stages whether or not a step record holds it — the
    stage is done when its gate, measured now, passes (break: the gated
    stage with no record is skipped)."""
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import tables
    from vsdd.state.surveys.done import stages

    _passing_gate(monkeypatch, "ingest")
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="ingest", cycle=CYCLE, session="s-relay",
                   subject="", request="")
    measured = stages(root, tables()[0]["ingest"], CYCLE, "",
                      run=run.get("id", ""))
    assert measured["state"] == "ok", measured
    assert "coverage" in measured["done"], measured


def test_a_reference_ingests_frame_source_is_the_clone(tmp_path, monkeypatch):
    """WB-wf-ingest-3: a reference run's ``config.frame.source`` is the
    clone's absolute root (``<root>/.reference/<subject>``) when the clone
    is there (break: the reference's name)."""
    _passing_gate(monkeypatch, "ingest")
    _converged(monkeypatch, "ingest")
    root = _prepare(tmp_path, admit=False)
    import subprocess

    clone = root / ".reference" / "acme"
    clone.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=clone, check=True)
    code, data, err = _survey(root, "ingest", "--subject", "acme")
    assert code == 0, err
    assert data["config"]["frame"]["mode"] == "reference"
    assert data["config"]["frame"]["source"] == str(root / ".reference" / "acme")


def test_corrupt_counters_rise_and_refusals_leave_the_default(
        tmp_path, monkeypatch):
    """WR-survey-build-18, the counters: a corrupt verdict record ends the
    survey on path H naming the record; a refusal leaves the counter's
    default (break: the handlers catch Exception)."""
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.store import StoreCorrupt, StoreRefused

    _passing_gate(monkeypatch, "spec")
    _converged(monkeypatch, "spec")
    root = _prepare(tmp_path, admit=False)

    def corrupt(*a, **k):
        # the scenarios subject's read is the specification's second unit,
        # a different try: the counter's own record is the one that corrupts
        subject = a[1] if len(a) > 1 else k.get("subject")
        if subject != "scenarios":
            raise StoreCorrupt("verdict-record", "the verdict file does not parse")
        from vsdd.state import verdicts as v

        return v.rounds_used(*a, **k)

    def refuses(*a, **k):
        raise StoreRefused("unknown", "no such record")

    monkeypatch.setattr(verdicts_mod, "rounds_used", corrupt, raising=False)
    code, data, err = _survey(root, "spec")
    assert code == 1, data
    assert "the verdict file does not parse" in str(data.get("error", "")), data
    monkeypatch.setattr(verdicts_mod, "rounds_used", refuses, raising=False)
    monkeypatch.setattr(verdicts_mod, "waivers", corrupt, raising=False)
    code, data, err = _survey(root, "spec")
    assert code == 1, data
    assert "the verdict file does not parse" in str(data.get("error", "")), data
    monkeypatch.setattr(verdicts_mod, "waivers", refuses, raising=False)
    code, data, err = _survey(root, "spec")
    assert code == 0, data  # both refusals: the defaults stand


def test_a_corrupt_gate_requirement_rises(tmp_path, monkeypatch):
    """WR-survey-build-18, the required checks: ``GR.required`` raising a
    store corruption ends the survey on path H naming it; only a refusal
    reads as the empty requirement (break: catch Exception)."""
    from vsdd.gates import gate_release as GR
    from vsdd.state.store import StoreCorrupt, StoreRefused

    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)

    def corrupt(route):
        raise StoreCorrupt("requirement", "the requirement file does not parse")

    def refuses(route):
        raise StoreRefused("unknown", "no such requirement")

    monkeypatch.setattr(GR, "required", corrupt, raising=False)
    code, data, err = _survey(root, "verify")
    assert code == 1, data
    assert "the requirement file does not parse" in str(data.get("error", "")), data
    monkeypatch.setattr(GR, "required", refuses, raising=False)
    code, data, err = _survey(root, "verify")
    assert code == 0, data  # the refusal leaves the steps alone


def test_stages_row_reads_the_verdict_at_the_records_subject(tmp_path):
    """WR-wf-ingest-C2-3 b: the stages row reads the verdict at the subject
    the run's own records carry — a project run's review records answer
    ``''``, so a read at the workflow's name counts no pass (break: the
    read at the workflow's name)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import Ctx, tables
    from vsdd.state.surveys.row_stages import _stages_row

    root = sbp.make(tmp_path)
    run = run_open(root, workflow="ingest", cycle=CYCLE, session="s-subj",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "ingest",
                     "name": name, "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    ctx = Ctx(root=root, frame=tables()[0]["ingest"], cycle=CYCLE,
              subject="", run_id=run.get("id", ""))
    ctx.measured = {"done": []}
    _stages_row(ctx)
    assert "review" in ctx.measured["done"], ctx.measured["done"]


def test_the_spec_checkpoint_closes_through_the_real_verdict(
        tmp_path, monkeypatch):
    """RS P9 a with no stand-in, the spec frame: the review records stored
    at the run's own subject converge the verdict; the checkpoint closes
    and opens the specification's decision."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.runs import run_open
    from vsdd.state import steps as steps_mod

    _passing_gate(monkeypatch, "spec")
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "spec",
                     "name": name, "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, data, err = _checkpoint(root, "spec", run.get("id", ""))
    assert code == 0, (data, err)
    from vsdd.state.decisions import decision_read

    record = decision_read(root, f"spec@{CYCLE}")
    assert record is not None and record["status"] == "open", data


def test_the_plan_checkpoint_closes_through_the_real_verdict(
        tmp_path, monkeypatch):
    """RS P9 a with no stand-in, the plan frame: the review records stored
    at the run's own subject (the script's review-stories method) converge
    the verdict; the checkpoint closes the closure and opens the plan's
    decision. The plan gate stands in passing — over the ceiling of agents,
    which is what opens the plan's decision; nothing else is stood in
    (STACK-survey-build-1)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.runs import run_open
    from vsdd.state import steps as steps_mod
    from vsdd.state import gate_evidence

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="plan", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "plan",
                     "name": name, "subject": "", "method": "review-stories",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [],
                     "coverage": [{"item": STORY, "state": "checked",
                                   "note": "ok"}]},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, data, err = _checkpoint(root, "plan", run.get("id", ""))
    assert code == 0, (data, err)
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read

    closure = closure_read(root, CYCLE, "plan", "") or {}
    assert closure.get("state") == "closed", closure
    record = decision_read(root, f"plan@{CYCLE}")
    assert record is not None and record["status"] == "open", data


def test_the_ingest_checkpoint_closes_through_the_real_verdict(
        tmp_path, monkeypatch):
    """RS P9 a with no stand-in, the project ingest: the review records
    stored at the run's own subject (the script's review-specs method)
    converge the verdict; the checkpoint closes the closure and opens the
    specification's decision. The ingest gate stands in passing; nothing
    else is stood in (STACK-survey-build-1)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state.runs import run_open
    from vsdd.state import steps as steps_mod

    _passing_gate(monkeypatch, "ingest")
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="ingest", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "ingest",
                     "name": name, "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, data, err = _checkpoint(root, "ingest", run.get("id", ""))
    assert code == 0, (data, err)
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read

    closure = closure_read(root, CYCLE, "ingest", "") or {}
    assert closure.get("state") == "closed", closure
    record = decision_read(root, f"spec@{CYCLE}")
    assert record is not None and record["status"] == "open", data


def test_the_survey_counts_the_stored_passes(tmp_path, monkeypatch):
    """WR-wf-ingest-C2-3, the counter: survey spec after two stored passes
    answers ``rounds_used`` 2 — read at the subject the records carry, not
    at the workflow's name (break: the workflow's name in the counters
    row)."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod
    from vsdd.state.runs import run_open

    _passing_gate(monkeypatch, "spec")
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="spec", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "spec",
                     "name": name, "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, data, err = _survey(root, "spec")
    assert code == 0, err
    assert data["rounds_used"] == 2, data


def test_a_waived_cap_verdict_closes_the_plan_checkpoint(tmp_path, monkeypatch):
    """WR-wf-ingest-C2-3, the waiver half: a plan review blocked at the cap
    whose key the person waived on ``finding.plan`` closes the checkpoint
    — the decision unit's waivers reach the verdict read at the records'
    subject (break: the waivers read at '')."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence, steps as steps_mod
    from vsdd.state.runs import run_open

    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 1}}})
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="plan", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "plan",
                     "name": name, "subject": "", "method": "review-stories",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    code, data, err = _checkpoint(root, "plan", run.get("id", ""))
    from vsdd.state import verdicts as verdicts_mod
    from vsdd.state.decisions import decision_open, settle_decision

    verdict = verdicts_mod.verdict(root, "", workflow="plan")
    keys = [str(one.get("key", "")) for one in (verdict.get("blocking") or [])]
    assert keys, "the blocked verdict carries no blocking key"
    # the person waives the key on `finding.plan` — the decision the
    # checkpoint's verdict row opens for a blocked review
    decision_open(root, cycle=CYCLE, kind="finding", subject="plan",
                  packet="# the plan review's blocking finding")
    settle_decision(root, f"finding.plan@{CYCLE}", "waive",
                    [("key", " ".join(keys))],
                    "the blocked finding is waived", "sess-x")
    late = run_open(root, workflow="plan", cycle=CYCLE, session="s-real-2",
                    subject="", request="")
    code, data, err = _checkpoint(root, "plan", late.get("id", ""))
    assert code == 0, (data, err)
    from vsdd.state.cycles import closure_read

    closure = closure_read(root, CYCLE, "plan", "") or {}
    assert closure.get("state") == "closed", closure


def test_the_feature_close_consumes_the_real_verdict(tmp_path, monkeypatch):
    """RS P9 a with no stand-in, the feature frame: the close rule reads
    the verdict computed from the run's own records — converged, it
    closes."""
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import steps as steps_mod
    from vsdd.state.runs import run_open
    from vsdd.state.surveys.feature import close_rule
    from vsdd.state.surveys import Ctx, tables

    _passing_gate(monkeypatch, "spec")
    root = _prepare(tmp_path, admit=False)
    run = run_open(root, workflow="feature", cycle=CYCLE, session="s-real",
                   subject="", request="")
    head = head_sha(root)
    for name, pass_ in (("review-adversary-l1-p1", 1),
                        ("review-adversary-l1-p2", 2)):
        result = {
            "step": {"run": run.get("id", ""), "workflow": "feature",
                     "name": name, "subject": "", "method": "review-specs",
                     "attempt": 1, "loop": 1, "pass": pass_},
            "agent_type": "vsdd-factory:adversary",
            "status": "done", "summary": "", "head": head, "artifacts": [],
            "gates": [],
            "data": {"reviewed_sha": head, "findings": [],
                     "claim_checks": [], "coverage": []},
        }
        steps_mod.store_step(root, result, "vsdd-factory:adversary", head)
    ctx = Ctx(root=root, frame=tables()[0]["feature"], cycle=CYCLE,
              subject="", run_id=run.get("id", ""))
    ctx.measured = {"done": ["checks"]}
    from vsdd.state.surveys.row_stages import _stages_row

    _stages_row(ctx)  # the real verdict appends the review stage
    assert "review" in ctx.measured["done"], ctx.measured
    assert close_rule(ctx) is True, ctx.measured


def test_verify_takes_an_open_hotfix_cycle_alone(tmp_path, monkeypatch):
    """D3 (widen-survey-build-r4-C1-2): a hotfix cycle alone answers path A —
    the frames' cycle row is the picked cycle's openness, not ``cycle_open``'s
    one-open-cycle-no-hotfix. The story the hotfix cycle carries is admitted
    and delivered, which ``verify_ready`` asks of a hotfix route. Break:
    ``cycle_open`` restored for the verify frame."""
    root = _prepare(tmp_path)
    sbp.close_cycle(root, CYCLE)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    sbp.deliver(root, hotfix, STORY)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": hotfix, "sha": sbp.head_of(root),
        "base": "", "route": "hotfix", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": ["prop-1"], "flaky": [],
    })
    from vsdd.state import verdicts as verdicts_mod

    sbp.stand_verdict(
        monkeypatch,
        lambda project, subject, workflow="story", cycle="": {
            "perimeter": "release", "subject": subject,
            "head": sbp.head_of(root), "passes": 1, "rounds_used": 1,
            "outcome": "converged", "reason": "clean",
            "blocking": [], "advisory": [], "deferred": [],
            "dismissed": [], "coverage_missing": [],
        } if workflow == "verify" else verdicts_mod.verdict(
            project, subject, workflow=workflow))
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["cycle"] == hotfix
    assert "more than one cycle is open" not in str(data)
    code, data, err = _checkpoint(root, "verify", data["run_id"])
    assert data["status"] in ("done", "needs_human"), data


def test_release_takes_an_open_hotfix_cycle_alone(tmp_path, monkeypatch):
    """D3 (widen-survey-build-r4-C1-2): ``survey release`` with the release
    decision approved in the hotfix cycle answers path A there; the close
    then answers M8, the survey's part done. Break: ``cycle_open`` restored
    for the release frame."""
    root = _prepare(tmp_path)
    sbp.close_cycle(root, CYCLE)
    hotfix = sbp.open_hotfix(root)
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=hotfix, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{hotfix}", "approve", [], "", "sess-x")
    code, data, err = _survey(root, "release")
    assert code == 0, err
    assert data["cycle"] == hotfix
    assert "more than one cycle is open" not in str(data)
    code, data, err = _checkpoint(root, "release", data["run_id"])
    assert code == 1, data
    assert "not released" in str(data.get("error", ""))


def test_verify_beside_the_product_cycle_takes_the_picked_cycle(
        tmp_path, monkeypatch):
    """D3 (widen-survey-build-r4-C1-2): beside the open product cycle,
    ``--cycle`` runs verify in the hotfix cycle and no --cycle runs it in the
    product cycle the pick order takes; no row answers `more than one cycle
    is open`. Break: ``cycle_open`` restored for the verify frame."""
    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    sbp.deliver(root, hotfix, STORY)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": hotfix, "sha": sbp.head_of(root),
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": ["prop-1"], "flaky": [],
    })
    code, data, err = _survey(root, "verify", "--cycle", hotfix)
    assert code == 0, err
    assert data["cycle"] == hotfix
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    assert data["cycle"] == CYCLE
    assert "more than one cycle is open" not in str(data)


def test_release_beside_the_product_cycle_takes_the_picked_cycle(
        tmp_path, monkeypatch):
    """D3 (widen-survey-build-r4-C1-2): beside the open product cycle,
    ``--cycle`` runs release in the hotfix cycle whose decision is approved;
    without --cycle the product cycle is picked and its unmet
    ``release_approved`` row is the answer. Break: ``cycle_open`` restored
    for the release frame."""
    root = _prepare(tmp_path)
    hotfix = sbp.open_hotfix(root)
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=hotfix, kind="release", packet="# release",
                  ref="refs/heads/develop", digest=sbp.head_of(root))
    settle_decision(root, f"release@{hotfix}", "approve", [], "", "sess-x")
    code, data, err = _survey(root, "release", "--cycle", hotfix)
    assert code == 0, err
    assert data["cycle"] == hotfix
    assert "more than one cycle is open" not in str(data)
    code, data, err = _survey(root, "release")
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["release_approved"]["met"] is False
    assert "more than one cycle is open" not in str(data["error"])


def test_release_without_an_open_cycle_lists_picked_cycle_open(
        tmp_path, monkeypatch):
    """widen-survey-build-r5-C1-1: with no cycle open at all ``survey
    release`` refuses on the precondition row — ``picked_cycle_open`` unmet
    with 'no cycle is open' — not silence. Break: the row answers met."""
    root = _prepare(tmp_path)
    sbp.close_cycle(root, CYCLE)
    code, data, err = _survey(root, "release")
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["picked_cycle_open"]["met"] is False
    assert rows["picked_cycle_open"]["detail"] == "no cycle is open"
    assert "picked_cycle_open: no cycle is open" in data["error"]


def test_picked_cycle_open_row_refuses_a_closed_cycle(tmp_path, monkeypatch):
    """widen-survey-build-r5-C1-1: the row itself, called on an open cycle's
    id, answers met and on a closed one unmet with the closed cycle named.
    Break: the row answers met (the same break as the release survey's)."""
    root = _prepare(tmp_path)
    from vsdd.state.preconditions import ROWS

    met, detail = ROWS["picked_cycle_open"](root, CYCLE, "")
    assert (met, detail) == (True, "")
    sbp.close_cycle(root, CYCLE)
    met, detail = ROWS["picked_cycle_open"](root, CYCLE, "")
    assert (met, detail) == (False, f"the picked cycle {CYCLE} is not open")


def test_verify_without_an_open_cycle_answers_preconditions(
        tmp_path, monkeypatch):
    """widen-survey-build-r5-C1-6: with no cycle open ``survey verify``
    refuses on the preconditions as ``release`` does — ``picked_cycle_open``
    unmet, and no 'could not finish' fault of an empty pick. Break: the
    request step reads the empty pick's record again."""
    root = _prepare(tmp_path)
    sbp.close_cycle(root, CYCLE)
    code, data, err = _survey(root, "verify")
    assert code == 1, data
    rows = {row["name"]: row for row in data["preconditions"]}
    assert rows["picked_cycle_open"]["met"] is False
    assert rows["picked_cycle_open"]["detail"] == "no cycle is open"
    assert "could not finish" not in str(data.get("error", ""))


def test_the_maintain_report_names_the_audit_unmeasured_only_so(
        tmp_path, monkeypatch):
    """widen-survey-build-r4-C1-3: the report's ``the dependency audit was
    not measured`` line is the audit check's absence (decisions-later-2.md
    row 7), not an empty finding list — a clean audit check gives no such
    line, and with no audit check among the measured ones the line stays.
    Break: the line keyed on the findings again."""
    import shutil

    from vsdd.gates import gate_sweep as GS
    from vsdd.state.cycles import closure_read

    def project(base, *checks):
        root = _prepare(base)
        shutil.rmtree(root / ".factory" / "cycles" / CYCLE)
        swept = [{"sweep": name, "run": "r-x", "sha": "0" * 40,
                  "truncated": False, "findings": findings, "fixable": []}
                 for name, findings in checks]
        monkeypatch.setattr(GS, "sweep_data", lambda proj, run: swept,
                            raising=False)
        monkeypatch.setattr(GS, "drop_run", lambda proj, run: None,
                            raising=False)
        return root

    # a clean audit check measured: no line, whatever its findings hold
    root = project(tmp_path, ("audit", []))
    code, data, err = _survey(root, "maintain")
    assert code == 0, err
    code, _data, err = _checkpoint(root, "maintain", data["run_id"])
    closure = closure_read(root, "_standing", "maintain", "") or {}
    assert closure.get("report") == ["- no sweep finding"], closure

    # no audit check among the measured ones: the line stays
    root = project(tmp_path / "absent", ("bench", [{
        "key": "bench:old", "title": "the dependency", "severity": "info",
        "category": "code", "scope": "unit", "owner": "product-owner",
        "location": {"path": "x"}, "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e"}]))
    code, data, err = _survey(root, "maintain")
    assert code == 0, err
    code, _data, err = _checkpoint(root, "maintain", data["run_id"])
    closure = closure_read(root, "_standing", "maintain", "") or {}
    assert closure.get("report") == [
        "- bench:old: info: the dependency",
        "- the dependency audit was not measured",
    ], closure
