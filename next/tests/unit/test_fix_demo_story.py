"""The fix-demo-story round: ORCH-421 (the plan gate's ``P-DEMO`` check on a
demo story with nothing to start), ORCH-422 (``gate demo`` writes
``report.md`` itself) and ORCH-427 (a product with nothing to start has no
evaluated hidden scenario: the assignment answers none and records the
reason).

The demo tests ride on ``tests.unit.test_gate_demo``'s own support;
everything else measures the plan gate's own evaluation on the shared
planning-gate project.
"""

from pathlib import Path
import re

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit import gate_project
from tests.unit._repo import set_keys
from tests.unit.gate_project import run_gate
from tests.unit.test_gate_demo import demo_ready
from vsdd.gates import gate_plan, gate_wave, schedule
from vsdd.gates import planlib as PL

STORY = gate_project.STORY

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

WAVES = {"W-01": ["S-1.01"], "W-02": ["S-1.02"], "W-03": ["S-1.03"]}


# --------------------------------------------------------------------------
# ORCH-421: the plan gate's P-DEMO check


def _demo_findings(root):
    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    return passed, [one for one in findings if one["key"].startswith("P-DEMO")]


def test_demo_true_without_run_command_is_a_plan_finding(tmp_path):
    """ORCH-421 (1): `demo: true` and an empty `commands.run` — the gate
    fails with one finding whose key begins `P-DEMO:nothing_to_start` and
    whose sentence names both remedies."""
    root = gp.project(tmp_path)
    set_keys(root, "commands", run="")
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", demo="true"))
    passed, findings = _demo_findings(root)
    assert passed is False, findings
    assert len(findings) == 1, findings
    one = findings[0]
    assert one["key"].startswith("P-DEMO:nothing_to_start"), one
    assert "demo: false" in one["title"], one
    assert "commands.run" in one["title"], one
    assert one["owner"] == PL.owner_of("stories"), one


def test_demo_true_with_run_command_is_not_touched(tmp_path):
    """ORCH-421 (2): the same story where `commands.run` stands — no such
    finding."""
    root = gp.project(tmp_path)  # the shared project sets a run command
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", demo="true"))
    _passed, findings = _demo_findings(root)
    assert findings == [], findings


def test_demo_false_without_run_command_passes_as_before(tmp_path):
    """ORCH-421 (3): `demo: false` and an empty run command — no finding,
    and the gate answers as the project answers without the check."""
    root = gp.project(tmp_path)
    set_keys(root, "commands", run="")
    passed, findings = _demo_findings(root)
    assert findings == [], findings
    control = gp.project(tmp_path / "control")
    control_passed, control_findings, _failures, _metrics = gate_plan.evaluate(
        control, "c-1")
    assert control_findings == [], control_findings
    assert passed == control_passed


def test_two_demo_stories_two_findings(tmp_path):
    """ORCH-421 (4): two demo stories — two findings, one a story, never one
    finding for all of them."""
    root = gp.project(tmp_path)
    set_keys(root, "commands", run="")
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", demo="true"))
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", demo="true"))
    passed, findings = _demo_findings(root)
    assert passed is False, findings
    assert len(findings) == 2, findings
    assert {Path(one["location"]["path"]).name for one in findings} == {
        "S-1.01.md", "S-1.02.md"}, findings


def test_fast_route_story_measure_names_the_demo_finding(tmp_path):
    """ORCH-421 (5): the fast route's `gate plan --story` measure of such a
    story names it too."""
    root = gp.project(tmp_path)
    set_keys(root, "commands", run="")
    run_id = gp.feature_run(root, "trivial")
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", cycle="c-feat-1",
                                               demo="true"))
    with gp.modules_installed([("app", ["app/**"], "low")]):
        judged = gate_plan.measure_story(root, "S-1.02", run_id)
    assert any(one["key"].startswith("P-DEMO:nothing_to_start")
               for one in judged["findings"]), judged["findings"]


# --------------------------------------------------------------------------
# ORCH-422: the demo gate writes report.md itself


def _demo_true(root) -> None:
    """The story's frontmatter flips to `demo: true`; the story keeps its
    one criterion."""
    story_file = next((Path(root) / ".factory" / "stories").glob(f"*/{STORY}.md"))
    text = story_file.read_text().replace("demo: false", "demo: true", 1)
    story_file.write_text(text)


def _recording_without_report(directory: Path) -> None:
    """Script and transcript for the story's one criterion, no report."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "AC-1.sh").write_text("echo demo\n", encoding="utf-8")
    (directory / "AC-1.txt").write_text("$ echo demo\ndemo\n", encoding="utf-8")


def test_gate_demo_writes_the_report_itself(tmp_path):
    """ORCH-422: a demo story with a script and a transcript for one
    criterion and NO report — the gate passes, writes the report, one line
    a criterion."""
    root, run, env, _green = demo_ready(tmp_path)
    _demo_true(root)
    directory = Path(root) / ".factory" / "demo" / "c-1" / STORY
    _recording_without_report(directory)
    code, result, _err = run_gate(root, "gate", "demo", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert result["metrics"]["mode"] == "recorded", result["metrics"]
    report = directory / "report.md"
    assert report.is_file()
    assert report.read_text(encoding="utf-8").splitlines() == [
        "AC-1: script AC-1.sh, transcript AC-1.txt"]


def test_gate_demo_without_scripts_fails_and_names_no_evidence(tmp_path):
    """ORCH-422: no script at all — the gate fails as before, and the report
    it writes names `no evidence recorded` for the criterion."""
    root, run, env, _green = demo_ready(tmp_path)
    _demo_true(root)
    directory = Path(root) / ".factory" / "demo" / "c-1" / STORY
    directory.mkdir(parents=True, exist_ok=True)
    code, result, _err = run_gate(root, "gate", "demo", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False
    assert any("no criterion has one script and a transcript" in one
               for one in result["failures"]), result["failures"]
    report = directory / "report.md"
    assert report.is_file()
    assert report.read_text(encoding="utf-8").splitlines() == [
        "AC-1: no evidence recorded"]


def test_a_report_left_by_hand_is_replaced(tmp_path):
    """ORCH-422: a report an agent or a person left is replaced by the
    tool's own."""
    root, run, env, _green = demo_ready(tmp_path)
    _demo_true(root)
    directory = Path(root) / ".factory" / "demo" / "c-1" / STORY
    _recording_without_report(directory)
    (directory / "report.md").write_text("# hand-written\n", encoding="utf-8")
    code, result, _err = run_gate(root, "gate", "demo", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    report = directory / "report.md"
    text = report.read_text(encoding="utf-8")
    assert "# hand-written" not in text, text
    assert text.splitlines() == ["AC-1: script AC-1.sh, transcript AC-1.txt"]


def test_table_mode_writes_no_report(tmp_path):
    """ORCH-422: a `demo: false` story writes no report."""
    root, run, env, _green = demo_ready(tmp_path)
    code, result, _err = gate_project.run_gate(
        root, "gate", "demo", "--story", STORY, "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert result["metrics"]["mode"] == "table", result["metrics"]
    assert not (Path(root) / ".factory" / "demo" / "c-1" / STORY
                / "report.md").exists()


# --------------------------------------------------------------------------
# ORCH-427: nothing to start, no evaluated hidden scenario


def _scenario(root, ident: str, contracts: list[str]) -> None:
    from tests.unit.state_fixtures import spec_file

    spec_file(root, f".factory/holdout/{ident}.md",
              f"---\nid: {ident}\ntitle: {ident}\nstatus: active\n"
              f"contracts: [{', '.join(contracts)}]\ncategory: ui\n"
              "must_pass: true\n---\n\n"
              f"## {ident}\nIt holds.\n")


def _three_scenario_project(tmp_path) -> Path:
    """The planning-gate project with three contracts, three stories citing
    them and three active scenarios, one a contract."""
    from tests.unit.state_fixtures import approve_spec, spec_file

    root = gp.project(tmp_path)
    for number in ("2", "3"):
        spec_file(root, gp.CONTRACT_REL.replace("1.01.001", f"1.01.00{number}"),
                  gp.CONTRACT_MD.replace("BC-1.01.001", f"BC-1.01.00{number}"))
    approve_spec(root, "c-1")
    _scenario(root, "HS-001", ["BC-1.01.001"])
    _scenario(root, "HS-002", ["BC-1.01.002"])
    _scenario(root, "HS-003", ["BC-1.01.003"])
    gp.write_story(root, "S-1.02",
                   gp.story_md("S-1.02", contracts=["BC-1.01.002"]))
    gp.write_story(root, "S-1.03",
                   gp.story_md("S-1.03", contracts=["BC-1.01.003"]))
    set_keys(root, "limits", stories_per_wave_run=1)
    return root


def _store_waves(root, waves: dict) -> None:
    from vsdd.state.cycles import closure_update

    def stamp(record: dict) -> None:
        record["waves"] = waves

    closure_update(root, "c-1", "plan", "", stamp)


def test_scenarios_with_a_run_command_answer_as_before(tmp_path):
    """ORCH-427: where a run command stands the assignment and P-SCEN answer
    as on the base, and the stored counts carry no reason."""
    root = _three_scenario_project(tmp_path)
    _store_waves(root, WAVES)
    stories = PL.stories_of(root, "c-1")
    assigned, _unassigned = schedule.scenario_assignment(root, WAVES, stories)
    assert assigned["W-01"] == ["HS-001"], assigned
    assert assigned["W-02"] == ["HS-002"], assigned
    assert assigned["W-03"] == ["HS-003"], assigned
    _passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert not [one for one in findings if one["key"].startswith("P-SCEN")], findings
    counts = schedule.scenario_counts(root, WAVES, stories)
    assert "reason" not in counts, counts
    assert not schedule.nothing_to_start(root)


def test_nothing_to_start_empties_the_assignment(tmp_path):
    """ORCH-427: with `commands.run` empty every wave has no scenario, the
    schedule's counts carry the reason, P-SCEN names no wave, and the wave
    gate's sample for the wave is empty."""
    root = _three_scenario_project(tmp_path)
    set_keys(root, "commands", run="")
    _store_waves(root, WAVES)
    stories = PL.stories_of(root, "c-1")
    assert schedule.nothing_to_start(root) is True
    assigned, _unassigned = schedule.scenario_assignment(root, WAVES, stories)
    assert all(not ids for ids in assigned.values()), assigned
    counts = schedule.scenario_counts(root, WAVES, stories)
    assert counts.get("reason") == "nothing to start", counts
    assert schedule.wave_scenarios(root, "c-1", "W-01") == []
    picked, _seed, _contracts = gate_wave.sample(root, "c-1", "W-01",
                                                 "head12000000")
    assert picked == []
    _passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert not [one for one in findings if one["key"].startswith("P-SCEN")], findings


def test_run_command_without_scenarios_still_asks_the_owner(tmp_path):
    """ORCH-427: a project with no scenario at all and a run command —
    P-SCEN still asks the product-owner for one."""
    root = gp.project(tmp_path)  # a run command stands; no scenario files
    _store_waves(root, {"W-01": ["S-1.01"]})
    _passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    pscen = [one for one in findings if one["key"].startswith("P-SCEN")]
    assert len(pscen) == 1, findings
    assert pscen[0]["key"].startswith("P-SCEN:uncovered"), pscen
    assert pscen[0]["key"].endswith("W-01"), pscen
    assert "the product-owner writes one" in pscen[0]["title"], pscen


# --------------------------------------------------------------------------
# The C1 round: what the first check left open


def test_method_leaves_the_report_to_the_gate():
    """ORCH-422 (b): the demo method leaves `report.md` to the gate — no
    line of methods/demo.md names `report.md` without saying that the gate
    writes it, and the step-3 line is the one that states the rule."""
    lines = (PLUGIN / "methods" / "demo.md").read_text(encoding="utf-8").splitlines()
    naming = [one for one in lines if "`report.md`" in one]
    assert naming, "no line of the demo method names report.md"
    for line in naming:
        assert "gate writes" in line, line
    step3 = [one for one in lines if re.match(r"^3\. ", one)]
    assert len(step3) == 1, step3
    assert "`report.md`" in step3[0] and "gate writes" in step3[0], step3[0]


def test_holdout_scenarios_steps_are_numbered_without_a_gap():
    """fix-demo-story-C1-2: the product-owner's steps read 1 to 4 with no
    gap, and the retired-contract rule stands as step 3."""
    lines = (PLUGIN / "methods" / "holdout-scenarios.md").read_text(
        encoding="utf-8").splitlines()
    steps = [one for one in lines if re.match(r"^\d+\. ", one)]
    numbers = [int(one.split(".", 1)[0]) for one in steps]
    assert numbers == [1, 2, 3, 4], steps
    assert steps[2].startswith("3. A scenario of a retired contract: "
                               "`status: retired`."), steps[2]
    assert "scenario ids and clause numbers" in steps[2], steps[2]


def _demo_true_two_criteria(root) -> None:
    """The story flips to `demo: true` and states a second criterion, the
    way test_gate_demo._set_demo_true prepares the recording."""
    story_file = next((Path(root) / ".factory" / "stories").glob(f"*/{STORY}.md"))
    text = story_file.read_text().replace("demo: false", "demo: true", 1)
    text = text.replace(
        "### AC-1 (BC-1.00.001)",
        "### AC-1 (BC-1.00.001)\n\n### AC-2 (BC-1.00.002)",
        1,
    )
    story_file.write_text(text)


def test_screenshot_named_in_the_report(tmp_path):
    """fix-demo-story-C1-3 (OWN2): AC-2 with only AC-2.png — the report's
    line names the screenshot."""
    root, run, env, _green = demo_ready(tmp_path)
    _demo_true_two_criteria(root)
    directory = Path(root) / ".factory" / "demo" / "c-1" / STORY
    _recording_without_report(directory)
    (directory / "AC-2.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 64)
    code, result, _err = run_gate(root, "gate", "demo", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    report = directory / "report.md"
    assert report.read_text(encoding="utf-8").splitlines() == [
        "AC-1: script AC-1.sh, transcript AC-1.txt",
        "AC-2: screenshot AC-2.png"]


def test_a_directory_named_report_md_is_a_recorded_failure(tmp_path):
    """fix-demo-story-C1-4: a directory named `report.md` in the evidence
    folder — the gate answers a recorded failure naming `report.md`, not an
    internal error."""
    root, run, env, _green = demo_ready(tmp_path)
    _demo_true(root)
    directory = Path(root) / ".factory" / "demo" / "c-1" / STORY
    _recording_without_report(directory)
    (directory / "report.md").mkdir()
    code, result, _err = run_gate(root, "gate", "demo", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 1 and result["passed"] is False, result
    assert len(result["failures"]) == 1, result["failures"]
    assert "report.md" in result["failures"][0], result["failures"]
    assert "could not be written" in result["failures"][0], result["failures"]


def test_a_hand_left_report_does_not_break_the_story_cap(tmp_path):
    """fix-demo-story-C1-3 (OWN3): the tool replaces the report BEFORE it
    judges the caps, so a hand-left oversized report is not counted."""
    root, run, env, _green = demo_ready(tmp_path)
    _demo_true(root)
    directory = Path(root) / ".factory" / "demo" / "c-1" / STORY
    _recording_without_report(directory)
    (directory / "report.md").write_text("hand-left " * 160_000,
                                         encoding="utf-8")
    assert (directory / "report.md").stat().st_size >= 1_600_000
    code, result, _err = run_gate(root, "gate", "demo", "--story", STORY,
                                  "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]
    report = directory / "report.md"
    assert report.read_text(encoding="utf-8").splitlines() == [
        "AC-1: script AC-1.sh, transcript AC-1.txt"]


def test_demo_non_boolean_left_to_p_valid(tmp_path):
    """fix-demo-story-C1-5: `demo: "false"` is not a boolean — P-VALID's
    finding, and no P-DEMO beside it: the check judges a boolean, never
    truthiness."""
    root = gp.project(tmp_path)
    set_keys(root, "commands", run="")
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", demo='"false"'))
    passed, findings, _failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert not [one for one in findings if one["key"].startswith("P-DEMO")], findings
    pvalid = [one for one in findings
              if "demo must be true or false" in one["title"]]
    assert pvalid, findings
    assert all(one["key"].startswith("P-VALID") for one in pvalid), pvalid
    assert passed is False, findings


def test_unreadable_configuration_answers_false(tmp_path):
    """fix-demo-story-C1-3 (OWN1): a configuration that does not parse is
    not hidden as `nothing to start` — the predicate answers False and the
    wave's scenarios stand."""
    root = _three_scenario_project(tmp_path)
    _store_waves(root, WAVES)
    (Path(root) / ".factory" / "factory.toml").write_text("\x00\n",
                                                          encoding="utf-8")
    from vsdd.config import ConfigError, load

    with pytest.raises(ConfigError):
        load(Path(root) / ".factory" / "factory.toml")
    assert schedule.nothing_to_start(root) is False
    assert schedule.wave_scenarios(root, "c-1", "W-01") == ["HS-001"]
