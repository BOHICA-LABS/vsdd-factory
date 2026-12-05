"""F-REQUIRE (plan widen/wave-3/flags-plan.md 7, q1, q2, q4): the four
keys refused while flags are not on, ``would_require``, the on clauses and
the criterion clause tied to flags-story's s4 over generated bodies."""

from __future__ import annotations

from pathlib import Path

from tests.unit import flags_plan_project as fp
from tests.unit.gate_plan_project import story_md
from vsdd.flags import plan_checks as PC
from vsdd.flags import story_checks as SCK


def _root(tmp_path, *, proposal=True):
    root = fp.project(tmp_path)
    if proposal:
        fp.proposal(root)
        fp.decision_record(root)
        fp.approve(root, flags="named")
        from vsdd.flags.fill import fill

        fill(root)
        from tests.unit.state_fixtures import integration_branch
        from vsdd.state import cycles as _cycles
        from vsdd.state.cycles import cycle_dir as _cycle_dir
        from vsdd.state.store import write_record as _write_record

        record = _cycles.cycle_read(root, "c-1") or {}
        record["baseline"] = integration_branch(root)
        _write_record(_cycle_dir(root, "c-1") / "cycle.json", record,
                      cap=None, schema="cycle-record")
    return root


def _record(root: Path, key: str, **fields) -> None:
    fp.flag_record(root, key, **fields)


def test_q1_while_off_each_key_refused(tmp_path):
    """Not on (off, requested): each of the four keys is refused;
    ``would_require`` lists the stories the setting asks for."""
    root = fp.project(tmp_path)
    fp.proposal(root)
    fp.decision_record(root)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="high", flag="wizard",
        flag_exempt="it is small"))
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:flag_key_off") and "S-1.01" in one["key"]
               for one in outcome.findings)
    assert outcome.metrics["would_require"] == []
    # with a baseline the high-risk feature story would be required
    from tests.unit.state_fixtures import integration_branch
    from vsdd.state import cycles
    from vsdd.state.cycles import cycle_dir
    from vsdd.state.store import write_record

    # D9 reads the cycle record's baseline: the product exists
    cycle_record = cycles.cycle_read(root, "c-1") or {}
    cycle_record["baseline"] = integration_branch(root)
    write_record(cycle_dir(root, "c-1") / "cycle.json", cycle_record,
                 cap=None, schema="cycle-record")
    outcome = PC.plan(root, "c-1")
    assert outcome.metrics["would_require"] == ["S-1.01"]


def test_q2_on_clauses(tmp_path):
    """On: required with neither, with ``flag_exempt`` (listed), with both;
    the record clauses; the exempt list."""
    root = _root(tmp_path)
    fp.write_story(root, "S-1.01", story_md("S-1.01", criticality="critical"))
    _record(root, "wizard")
    # required with neither: a criterion naming flag off is also demanded
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings]
    assert any(k.startswith("F-REQUIRE:required_no_flag") for k in keys)
    # with flag_exempt it is listed, not refused
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag_exempt="small"))
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-REQUIRE:required_no_flag")]
    assert outcome.metrics["exempt"] == [{"story": "S-1.01", "reason": "small"}]
    # with both flag and flag_exempt: refused
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard", flag_exempt="small",
        extra="\n## Criteria\nFlip it: flag off.\n"))
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:flag_and_exempt")
               for one in outcome.findings)
    # a sound flagged story with the criterion passes
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nTurn it off: flag off.\n"))
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-REQUIRE")], outcome.findings


def test_q2_criterion_tie_over_generated_bodies(tmp_path):
    """The tie q2: over 200 generated story bodies written as story files,
    ``PC.plan``'s ``no_flag_off`` is what flags-story's s4 reads from the
    same files through the store (finding WR-flags-plan-10)."""
    import random

    rng = random.Random(20261202)
    root = _root(tmp_path)
    _record(root, "wizard")
    expected: dict[str, bool] = {}
    for index in range(200):
        story = f"S-{300 + index}.01"
        criterion = []
        if rng.random() < 0.6:
            criterion.append("Turn the feature FLAG OFF. and back.")
        if rng.random() < 0.3:
            criterion.append("```\nfence: flag off in a fence?\n```")
        if rng.random() < 0.2:
            criterion.append("flag off, lower case beside FLAG OFF.")
        body = fp.flagged_story(story, kind="feature", criticality="low",
                                flag="wizard",
                                extra="\n" + "\n".join(criterion))
        if rng.random() < 0.4:
            # a preamble word outside every acceptance criterion: the
            # criteria's own reader does not see it, a whole-body reader
            # would — the tie's divergence
            body = body.replace(
                "## Acceptance criteria",
                "Outside the criteria the story mutters flag off in "
                "passing.\n\n## Acceptance criteria", 1)
        fp.write_story(root, story, body)
        from vsdd.state.artifacts import load_artifact

        # s4's side: the store's reading of the story's criteria
        artifact = load_artifact(root, story)
        texts = SCK.criteria_texts(artifact.body)
        expected[story] = any(SCK.names_flag_off(one) for one in texts.values())
    outcome = PC.plan(root, "c-1")
    # the finding's subject — the last field of the key — is the story id
    refused = {one["key"].rsplit(":", 1)[-1] for one in outcome.findings
               if one["key"].startswith("F-REQUIRE:no_flag_off")}
    assert len(expected) == 200 and any(expected.values())         and not all(expected.values())
    for story, says_off in expected.items():
        assert (story not in refused) == says_off, story


def test_q2_descoped_story_is_not_judged(tmp_path):
    """A descoped story (its blocking unit decision rejected) is not judged
    (finding WR-flags-plan-10): its flag keys draw no finding."""
    from vsdd.state import decisions
    from vsdd.state.cycles import closure_update
    from vsdd.state.surveys.packet import open_unit_decision

    root = _root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    _record(root, "wizard")
    fp.write_story(root, "S-9.01", fp.flagged_story(
        "S-9.01", criticality="critical", flag="nosuchflag",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:no_record")
               and "S-9.01" in one["key"] for one in outcome.findings), \
        outcome.findings
    # the descope: a rejected blocked decision the story's closure names
    open_unit_decision(root, cycle="c-1", kind="blocked", unit="S-9.01",
                       detail={"summary": "blocked", "reason": "stuck"})
    decisions.settle_decision(root, "blocked.S-9.01", "descope", [], "",
                              "fixture-session")
    closure_update(root, "c-1", "story", "S-9.01",
                   lambda record: record.update({"decision": "blocked.S-9.01"}))
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings if "S-9.01" in one["key"]], \
        outcome.findings


def test_q4_off_case_through_bin_vsdd(tmp_path):
    """1.4 row 9 through the tool: a story with ``flag`` while flags are
    not on is refused, exit 1 (finding WR-flags-plan-1)."""
    import os
    import subprocess

    from tests.unit.story_ready import write_caller
    from vsdd.state.runs import run_open

    # flags are not on: a project with the proposal but no approval
    root = fp.project(tmp_path / "off", flags=False)
    fp.proposal(root)
    fp.decision_record(root)
    run_id = run_open(root, workflow="story", cycle="c-1",
                      session="fixture-session", subject="S-1.02")["id"]
    fp.write_story(root, "S-1.02", fp.flagged_story(
        "S-1.02", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    bin_vsdd = Path(__file__).resolve().parents[2] / "plugins/vsdd-factory/bin/vsdd"
    # one marker per call: the run consumes the caller marker that the
    # hook runner writes for it (the gate works for a run)
    caller = write_caller(root)
    env = {**os.environ, "HOME": str(tmp_path), "VSDD_CALLER": caller}
    proc = subprocess.run(
        [str(bin_vsdd), "-C", str(root), "gate", "plan", "--story",
         "S-1.02", "--run", run_id, "--json"],
        capture_output=True, text=True, timeout=120, env=env,
        stdin=subprocess.DEVNULL)
    assert proc.returncode == 1, (proc.returncode, proc.stdout, proc.stderr)
    assert "flag_key_off" in proc.stdout, proc.stdout


def test_q4_story_scope(tmp_path):
    """1.4 rows 4, 9: ``--story`` judges that story and its records only."""
    root = _root(tmp_path)
    fp.write_story(root, "S-1.01", story_md("S-1.01"))
    fp.write_story(root, "S-1.02", fp.flagged_story("S-1.02", flag="nosuch"))
    outcome = PC.plan(root, "c-1", story="S-1.02")
    keys = [one["key"] for one in outcome.findings]
    assert any("S-1.02" in one for one in keys)
    assert not any("S-1.01" in one for one in keys)


def test_q2_flag_naming_a_dead_record(tmp_path):
    """A flag whose record is dropped or removed is refused (finding
    WR-flags-plan-10): ``record_dropped`` on the story that names it."""
    root = _root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    _record(root, "wizard", status="dropped")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:record_dropped")
               for one in outcome.findings), outcome.findings
    # a record that reads active is no refusal
    _record(root, "wizard")
    outcome = PC.plan(root, "c-1")
    assert not [one for one in outcome.findings
                if one["key"].startswith("F-REQUIRE:record_dropped")], \
        outcome.findings


def test_q2_removed_record_fires_record_removed(tmp_path):
    """A delivered fix story whose ``flag_change: remove`` removes the flag:
    ``record_removed`` on a second story behind the same flag (finding
    WR-flags-plan-10, the break that keeps ``record_removed`` from ever
    firing)."""
    from vsdd.state.cycles import closure_update

    root = _root(tmp_path)
    _record(root, "wizard")
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))
    # the delivered fix story that removes the flag
    fp.write_story(root, "S-1.03", fp.flagged_story(
        "S-1.03", kind="fix", criticality="low", flag="wizard",
        flag_change="remove", extra="\n## Criteria\nflag off.\n"))
    closure_update(root, "c-1", "story", "S-1.03",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "0" * 40}))
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:record_removed")
               and "S-1.01" in one["key"] for one in outcome.findings), \
        outcome.findings


def test_q2_change_enable_draws_no_behind_clause(tmp_path):
    """A ``flag_change: enable`` story with ``flag`` set runs none of the
    behind-only clauses (finding WR-flags-plan-10, the break that runs them
    for every story with flag): no ``not_boolean`` although the record is a
    string, no ``no_flag_off``, none of the owner and encoded clauses."""
    root = _root(tmp_path)
    _record(root, "wizard", type="string", default="off")  # not boolean
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", kind="feature", criticality="critical", flag="wizard",
        flag_change="enable",
        extra="\n## Criteria\nflag off.\n"))
    outcome = PC.plan(root, "c-1")
    keys = [one["key"] for one in outcome.findings
            if one["key"].startswith("F-REQUIRE:")]
    assert not [one for one in keys if any(code in one for code in
                ("not_boolean", "no_flag_off", "owner_not_reached",
                 "encoded_collision"))], keys
    assert not [one for one in keys if "change_without_flag" in one], keys


def test_q3_refused_memory_leaves_the_plan_unmeasured(tmp_path):
    """The memory's ``refused`` makes F-REQUIRE unmeasured: the line in
    ``metrics.flags.unmeasured``, the finding under F-REQUIRE, the gate
    failing (findings WR-flags-plan-3, WR-flags-plan-13)."""
    import json as _json

    from vsdd.gates import gate_plan

    root = _root(tmp_path)
    memory_path = root / ".factory" / "local" / "flags.json"
    memory_path.parent.mkdir(parents=True, exist_ok=True)
    memory_path.write_text(_json.dumps({
        "schema": 1,
        "refused": {"at": "2026-12-02T00:00:00Z", "error": "the store burned"},
    }), encoding="utf-8")
    outcome = PC.plan(root, "c-1")
    assert any("the last fill was refused" in one
               for one in outcome.metrics["unmeasured"]), outcome.metrics
    assert any(one["key"].startswith("F-REQUIRE:unmeasured")
               for one in outcome.findings), outcome.findings
    result = gate_plan.measure(root, "", "")
    assert result["passed"] is False
    # under --story the refused fill is unmeasured the same way
    story_outcome = PC.plan(root, "c-1", story="S-1.02")
    assert any("the last fill was refused" in one
               for one in story_outcome.metrics["unmeasured"])


def test_q3_required_keys_empty_are_unmeasured(tmp_path):
    """M3 (finding WR-flags-plan-3, the plan side): a key of
    ``CHOICE_REQUIRED`` F-READY reads that is empty is the M3 line and a
    finding under F-READY (finding WR-flags-plan-C1-3), never a quiet
    pass."""
    from pathlib import Path as _Path

    root = _root(tmp_path)
    ft = _Path(root) / ".factory" / "factory.toml"
    text = ft.read_text(encoding="utf-8")
    text = text.replace('runbook = "docs/runbook.md"', 'runbook = ""', 1)
    text = text.replace('interface = ["src/flags/**"]', 'interface = []', 1)
    ft.write_text(text, encoding="utf-8")
    outcome = PC.plan(root, "c-1")
    lines = outcome.metrics["unmeasured"]
    for key in ("flags.runbook", "flags.interface"):
        assert any(f"{key} is empty, so F-READY cannot measure" in one
                   for one in lines), lines
    assert any(one["key"].startswith("F-READY:unmeasured")
               and one["key"].endswith("flags.runbook")
               for one in outcome.findings), outcome.findings
    assert any(one["key"].startswith("F-READY:unmeasured")
               and one["key"].endswith("flags.interface")
               for one in outcome.findings), outcome.findings


def test_q3_hub_layout_fails_the_plan(tmp_path):
    """A hub is refused in ``plan``, the sentence naming the member remedy
    — at a hub the flag checks run once a member (finding WR-flags-plan-3,
    the break that removes plan's hub branch; the widening's hub-gates
    rules the sentence, its round r2 leg c)."""
    from tests.unit._repo import set_keys

    root = _root(tmp_path)
    set_keys(root, "project", layout="hub")
    outcome = PC.plan(root, "c-1")
    assert any("at a hub the flag checks run once a member" in one["observed"]
               for one in outcome.findings), outcome.findings
    from vsdd.gates import gate_plan

    assert gate_plan.measure(root, "", "")["passed"] is False


def test_q3_integration_head_raises_on_a_broken_repository(tmp_path):
    """A real repository whose ``rev-parse`` fails with a code other than 1
    makes ``integration_head`` raise ``GitError``; an absent or unborn
    branch answers ``''`` (finding WR-flags-plan-3, the break that answers
    ``''`` for every GitError)."""
    import pytest

    from tests.unit._repo import set_keys
    from vsdd.state.gitrun import GitError

    root = _root(tmp_path)
    (root / ".git" / "HEAD").write_text("garbage\n", encoding="utf-8")
    config = PC.load_config(root)
    with pytest.raises(GitError):
        PC.integration_head(root, config)
    # an absent branch is the empty head, no raise
    whole = _root(tmp_path / "absent")
    set_keys(whole, "branches", integration="unborn-branch")
    config = PC.load_config(whole)
    assert PC.integration_head(whole, config) == ""


def test_q3_config_error_leaves_choice_and_plan(tmp_path):
    """Only a ``ConfigError`` of the project's configuration leaves
    ``choice`` and ``plan`` (finding WR-flags-plan-19): an invalid
    ``factory.toml`` raises in both, and in ``departures``."""
    import pytest

    from vsdd.config import ConfigError

    root = _root(tmp_path)
    (root / ".factory" / "factory.toml").write_text("not toml ][\n",
                                                    encoding="utf-8")
    with pytest.raises(ConfigError):
        PC.choice(root)
    with pytest.raises(ConfigError):
        PC.plan(root, "c-1")
    with pytest.raises(ConfigError):
        PC.departures(root, "c-1")


def test_q3_record_unmeasured_under_f_record_and_head_fault_under_f_ready(
        tmp_path, monkeypatch):
    """The tagged unmeasured lines sit under their own checks (finding
    WR-flags-plan-C1-3): an unreadable flag record is
    ``F-RECORD:unmeasured`` located at the record, and a git fault at the
    integration head is ``F-READY:unmeasured``."""
    from vsdd.state.gitrun import GitError

    # an unreadable flag record: F-RECORD:unmeasured at the record's file
    root = _root(tmp_path)
    record_rel = ".factory/stories/flags/wizard.md"
    (Path(root) / record_rel).write_bytes(b"\xff\xfe not utf-8\n")
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:unmeasured")
               and one["key"].endswith(record_rel)
               for one in outcome.findings), outcome.findings
    assert any(one["key"].startswith("F-RECORD:unmeasured")
               and one["location"]["path"] == record_rel
               for one in outcome.findings), outcome.findings
    # PC.integration_head raising GitError: F-READY:unmeasured
    root2 = _root(tmp_path / "head")
    fp.write_story(root2, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))

    def broken(project, config):
        raise GitError("rev-parse failed", 128, "fatal: bad HEAD")

    monkeypatch.setattr(PC, "integration_head", broken)
    outcome = PC.plan(root2, "c-1")
    assert any(one["key"].startswith("F-READY:unmeasured")
               and "the integration head cannot be read" in one["observed"]
               for one in outcome.findings), outcome.findings


def test_q3_unit_decision_fault_keeps_the_story_judged(tmp_path, monkeypatch):
    """A fault reading a story's unit decision keeps the story judged and
    adds the unmeasured line, located at the story's file (finding
    WR-flags-plan-19); it is never read as ``not descoped`` quietly."""
    import vsdd.state.story_unit as story_unit
    from vsdd.state.store import StoreError

    root = _root(tmp_path)
    fp.write_story(root, "S-1.01", fp.flagged_story(
        "S-1.01", criticality="critical", flag="wizard",
        extra="\n## Criteria\nflag off.\n"))

    def broken(*a, **k):
        raise StoreError("the unit decision is unreadable")

    monkeypatch.setattr(story_unit, "unit_decisions", broken)
    outcome = PC.plan(root, "c-1")
    assert any("the unit decision of S-1.01 cannot be read: the unit "
               "decision is unreadable" in one
               for one in outcome.metrics["unmeasured"]), outcome.metrics
    assert any(one["key"].startswith("F-REQUIRE:unmeasured")
               and "S-1.01" in one["key"] for one in outcome.findings), \
        outcome.findings
    # the story stays judged: its own clauses are measured still
    assert any(one["key"].startswith("F-REQUIRE:")
               and not one["key"].startswith("F-REQUIRE:unmeasured")
               and "S-1.01" in one["key"] for one in outcome.findings), \
        outcome.findings


def test_q3_story_fault_lines_carry_the_story_rel(tmp_path, monkeypatch):
    """The unmeasured line of an unreadable story carries the story's rel
    when the story is known (finding WR-flags-plan-C1-3): it is not located
    at the configuration's file."""
    import vsdd.state.artifacts as artifacts
    from vsdd.state.store import StoreError

    root = _root(tmp_path)
    # a story of another cycle: in the registry, not among c-1's stories
    fp.write_story(root, "S-6.01", fp.flagged_story(
        "S-6.01", cycle="c-2", criticality="critical"))
    owner_rel = ".factory/stories/E-6/S-6.01.md"
    fp.flag_record(root, "wizard", story="S-6.01",
                   remove_when="after:S-1.01")

    def broken(*a, **k):
        raise StoreError("the store is unavailable")

    monkeypatch.setattr(artifacts, "load_artifact", broken)
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-RECORD:unmeasured")
               and one["location"]["path"] == owner_rel
               for one in outcome.findings), outcome.findings
    assert any(one["key"].startswith("F-RECORD:unmeasured")
               and one["location"]["path"] == ".factory/stories/E-1/S-1.01.md"
               for one in outcome.findings), outcome.findings


def test_plan_configuration_load_fault_is_unmeasured(tmp_path, monkeypatch):
    """The configuration read sits inside the checked region (5.1): a fault
    that is no configuration error answers an F-REQUIRE unmeasured finding,
    it does not escape the check (widen-hub-gates-r2-C1-5)."""
    root = fp.project(tmp_path)

    def broken(*a, **k):
        raise OSError("the configuration tree is unreadable")

    monkeypatch.setattr(PC, "_load", broken)
    outcome = PC.plan(root, "c-1")
    assert any(one["key"].startswith("F-REQUIRE:unmeasured")
               and "the configuration cannot be read" in str(one["title"])
               for one in outcome.findings), outcome.findings
    assert any("the configuration cannot be read" in str(line)
               for line in outcome.metrics["unmeasured"]), outcome.metrics
