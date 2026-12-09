"""ORCH-481, its product part: a baseline part whose command is configured
and whose report key is not is measured in mode ``exit`` at the base — the
exit code alone, with a reason that names the missing report key — and a
command that failed at the base in mode ``exit`` cannot fail a story's gate,
in the words the lint check has today. ``none`` stays for a part whose
command is unset. A command that cannot start at the base (126, 127) is no
measure (the orchestrating session's ruling of 2026-12-05): the part stays
unmeasured and the gate judges the command as it did before.

Through the real take and the real green gate, as the landed tests reach
them (the helpers of ``test_baseline_green``).

The second round (the confirmation's findings): the excuse line of the
ingest's packet is written only for a finding part whose report key is not
configured, never for tests (C1-1); the no-measure rule for a command that
cannot start holds also in the report-configured branch (C1-2 part 1) and,
extended to the story's head, a command that cannot start there keeps its
failure line whatever the verdict (C1-2 part 2, on the ruling's rationale).

The close-out's round on ORCH-1025: the tests part measured `exit` by a
failing status takes a packet line of its own, saying what the record does
at the gates — the C1-1 never-for-tests part turned with it
(test_packet_tests_part_gets_its_own_exit_line).
"""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace

import pytest

from tests.design import design_path
from tests.unit import gate_project
from tests.unit._repo import set_keys
from tests.unit.test_baseline_green import (
    FLAKE_CLASS,
    case,
    green,
    make,
    name_baseline,
    red_passes,
    story_base,
    suite,
)
from vsdd.gates import baseline as BL
from vsdd.state.cycles import cycle_read, cycle_write

EXIT1 = f"{sys.executable} -c 'import sys; sys.exit(1)'"

#: The remedy's sentences of the tests part in mode ``exit`` (the fifth
#: round's rulings (Z1) to (Z3), way (c)): the refusal at a story's green
#: gate says what this gate needs to measure the part again; at every other
#: caller it says that the wave gate measures no part again and names where
#: the measuring happens. The report key stands already wherever a tests
#: part is in mode ``exit`` (the part answers ``exit`` only with its key
#: configured), so no sentence sends anyone to configure a key.
GREEN_TEST_REMEDY = ("this gate measures the part again once it has kept a "
                     "readable report of the suite at the story's base, at "
                     "the path commands.test_report names (the run that "
                     "first keeps it measures the part at the next run)")
WAVE_TEST_REMEDY = ("the wave gate measures no part again: a story's green "
                    "gate does, once it has kept a readable report of the "
                    "suite at that story's base (the run that first keeps "
                    "it measures the part at the next run)")

LINT_FLAGGER = """\
import json, sys
sys.exit(json.loads(open("flag.json", encoding="utf-8").read())["lint"])
"""

COUNTER = """\
import os, sys
with open(sys.argv[1], "a", encoding="utf-8") as fh:
    fh.write(os.getcwd() + "\\n")
sys.exit(1)
"""

FLAGGER = """\
import json, sys
sys.exit(json.loads(open("flag.json", encoding="utf-8").read())["format"])
"""


def _take_ingest(root, base: str) -> dict:
    """The cycle names `ingest`, the record is created at `base` and taken
    through a real job (the landed `name_baseline`'s shape)."""
    record = cycle_read(root, "c-1") or {}
    record["baseline"] = "ingest"
    cycle_write(root, record)
    BL.create(root, "ingest", head=base)
    taken = BL.take_job(root, "ingest", base, wait=180)
    assert taken.get("ok") is True, taken.get("error")
    return taken


def test_measure_a_base_part_modes(tmp_path):
    """The measure of the entry's part (a), first arm: `format_check` a
    command that exits 1 and no `format_report`; `lint` a command that exits
    1 whose `lint_report` names a path the command never writes. The take's
    record reads format `exit` (with the exit code) and lint `exit`. Red on
    the base: the format part stood in `none`, unmeasured."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands", lint=EXIT1, lint_report="sarif:build/lint.sarif")
    set_keys(root, "commands", format_check=EXIT1)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    fmt = taken["parts"]["format"]
    lint = taken["parts"]["lint"]
    assert fmt["mode"] == "exit", fmt
    assert fmt["exit"] == 1, fmt
    assert "commands.format_report" in fmt["reason"], fmt
    assert lint["mode"] == "exit" and lint["exit"] == 1, lint
    stored = BL.read(root, "ingest")
    assert stored.parts["format"].mode == "exit"
    assert stored.parts["format"].exit == 1
    assert stored.parts["format"].at == base  # measured at the base


def test_measure_a_green_excuses_both_commands(tmp_path):
    """The measure of the entry's part (a), second arm, through the real
    green gate: both `lint` and `format_check` configured without their
    report keys being satisfiable, each exiting 1 at the base. The green gate
    of a story that leaves the failing files alone names neither command and
    its notes hold each part's sentence. Red on the base: the gate failed
    with `commands.format_check failed (exit 1)`."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands", lint=EXIT1, lint_report="sarif:build/lint.sarif")
    set_keys(root, "commands", format_check=EXIT1)  # and NO format_report
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert not any("commands.lint failed" in one for one in result["failures"])
    assert not any("commands.format_check failed" in one
                   for one in result["failures"])
    notes = result["metrics"]["notes"]
    assert any(one.startswith("format failed at the baseline") for one in notes), notes
    assert any(one.startswith("lint failed at the baseline") for one in notes), notes


def test_entry_second_test_format_report_named(tmp_path):
    """The entry's second test by name: the same base with a
    `format_report` configured and read (the part in mode `ids`) — a new
    format finding fails the gate by name and the inherited one does not.
    The new finding stands in a file the story's diff does not touch
    (way B holds: a finding new against the record fails, however the file
    came to fail)."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands",
             format_check=f"{sys.executable} tools/fake_lint.py build/format.sarif",
             format_report="sarif:build/format.sarif")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["format"]["mode"] == "ids", taken["parts"]["format"]
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "findings.json": json.dumps({
                                         "linty": [
                                             {"rule": "R1", "path": "src/mod.py", "line": 2}]}),
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, with one more format finding")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "new format finding: linty R1 src/mod.py:2" in result["failures"]
    assert not any("commands.format_check failed" in one
                   for one in result["failures"])


def test_d_part_that_passed_at_base_fails_when_it_fails_now(tmp_path):
    """(d): a part in mode `exit` that passed at the base (exit 0) and fails
    at the story's head fails the gate with its command's line."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(FLAGGER, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"format": 0}), encoding="utf-8")
    _commit_all(root, "the flagger and its flag")
    set_keys(root, "commands",
             format_check=f"{sys.executable} tools/flagger.py")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["format"]["mode"] == "exit", taken["parts"]["format"]
    assert taken["parts"]["format"]["exit"] == 0, taken["parts"]["format"]
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"flag.json": json.dumps({"format": 1}),
                                     "tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and the format check now fails")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert "commands.format_check failed (exit 1)" in result["failures"]


def test_d_command_unset_stays_none(tmp_path):
    """(d): a part whose command is unset stays `none` — never risable while
    the key is unset — and the gate names no command it did not run."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    fmt = taken["parts"]["format"]
    assert fmt["mode"] == "none", fmt
    assert fmt["exit"] is None, fmt
    from vsdd.config import load

    config = load(root / ".factory" / "factory.toml")
    stored = BL.read(root, "ingest")
    row = next(one for one in BL.PARTS if one.name == "format")
    assert BL._risable_today(root, row, stored.parts["format"], config, base,
                             False) is False
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert not any("format" in one for one in result["failures"])
    assert not any(one.startswith("format ") for one in result["metrics"]["notes"])


def test_d_command_that_cannot_start_stays_unmeasured(tmp_path):
    """The ruling of 2026-12-05: a command that cannot be started at the base
    (exit 127) is no measure — the part stays unmeasured and the gate's
    answer for the command is today's (`commands.format_check failed
    (exit 127)`); a tool that never ran is not excused."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands", format_check="definitely-not-a-tool-xyz")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    fmt = taken["parts"]["format"]
    assert fmt["mode"] == "none", fmt
    assert "127" in fmt["reason"], fmt
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "commands.format_check failed (exit 127)" in result["failures"]


def test_d_cannot_start_with_report_configured(tmp_path):
    """C1-2 part 1: a command that cannot start at the base is no measure
    also when its report key IS configured — the part stays `none` with the
    ruling's reason, and the green gate answers the command's own line
    (`commands.format_check failed (exit 127)`), not the excuse. Red on the
    round's first mark: the take recorded `exit` 127 with an unreadable
    report and the gate excused the command."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands",
             format_check="definitely-not-a-tool-xyz --check",
             format_report="sarif:build/format.sarif")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    fmt = taken["parts"]["format"]
    assert fmt["mode"] == "none", fmt
    assert "127" in fmt["reason"], fmt
    stored = BL.read(root, "ingest")
    assert stored.parts["format"].mode == "none", stored.parts["format"]
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "commands.format_check failed (exit 127)" in result["failures"]
    assert not any(one.startswith("format failed at the baseline")
                   for one in result["metrics"]["notes"]), result["metrics"]["notes"]


def test_d_cannot_start_at_the_head_keeps_the_line(tmp_path):
    """C1-2 part 2, ruling (1) of 2026-12-05 extended to the story's head: a
    part in mode `exit` that failed at the base (exit 1, no report key) whose
    command cannot start at the head (exit 127) keeps its command's failure
    line whatever the verdict — a tool that never ran is no inherited
    failure, and a check may not pass because it could not be measured."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(FLAGGER, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"format": 1}), encoding="utf-8")
    _commit_all(root, "the flagger and its flag")
    set_keys(root, "commands",
             format_check=f"{sys.executable} tools/flagger.py")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["format"]["mode"] == "exit", taken["parts"]["format"]
    assert taken["parts"]["format"]["exit"] == 1, taken["parts"]["format"]
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"flag.json": json.dumps({"format": 127}),
                                     "tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and the format tool cannot start")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "commands.format_check failed (exit 127)" in result["failures"]
    # C2-1: no excuse's note stands beside the kept failure line; the judge's
    # note here says the cannot-start sentence.
    assert not any(one.startswith("format failed at the baseline")
                   for one in result["metrics"]["notes"]), result["metrics"]["notes"]
    assert any("cannot start at this gate" in one
               for one in result["metrics"]["notes"]), result["metrics"]["notes"]


TRACKED_SARIF = ("{\"runs\":[{\"tool\":{\"driver\":{\"name\":\"Lint\"}},"
                 "\"results\":[{\"ruleId\":\"R1\"}]}]}")


def test_head_block_alone_keeps_the_tracked_line(tmp_path):
    """fix-baseline-exit-r2-C1-1: the green gate's head block (a command that
    cannot start keeps its failure line whatever the verdict) alone decides
    the case where the part reads `ids` and its report is tracked and still
    lists the baseline's findings: lint exits 127 at the head, the tracked
    report survives `_drop_report` and reads as the baseline's own, the
    verdict does not fail — and only the block keeps
    `commands.lint failed (exit 127)` at the gate. Red with the block out:
    the gate passes with a lint that never ran."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    reports = root / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "lint.sarif").write_text(TRACKED_SARIF, encoding="utf-8")
    set_keys(root, "commands", lint="true",
             lint_report="sarif:reports/lint.sarif")
    _commit_all(root, "the tracked sarif")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["lint"]["mode"] == "ids", taken["parts"]["lint"]
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", lint=_exit_cmd(127))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a lint that cannot start")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "commands.lint failed (exit 127)" in result["failures"], \
        result["failures"]
    notes = result["metrics"]["notes"]
    assert not any("cannot fail this gate" in one for one in notes), notes


def test_b_base_measure_once_over_two_gates(tmp_path):
    """(b), brought to the second round's ruling (was: the command ran at
    the base once, the take's run, and no gate ran it again): the excused
    part is measured again at each story's base by the green gate's prepare
    (ORCH-664), one run a gate, until it passes there — the take's run, then
    one run a green gate, each in a detached `_tmp-baseline-` tree, the head
    runs beside them."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    counter = tmp_path / "count_format.py"
    counter.write_text(COUNTER, encoding="utf-8")
    log = tmp_path / "runs.log"
    set_keys(root, "commands",
             format_check=f"{sys.executable} {counter} {log}")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, first, _err = green(root, run, env)
    assert code == 0 and first["passed"] is True, first["failures"]
    gate_project.commit_story(root, {"suite.json": json.dumps(suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own"),
        case("tests.mod", "Suite::test_more")))}, "the head moves")
    code, second, _err = green(root, run, env)
    assert code == 0 and second["passed"] is True, second["failures"]
    lines = [one for one in log.read_text(encoding="utf-8").splitlines() if one]
    at_base = [one for one in lines if "_tmp-baseline-" in one]
    assert len(at_base) == 3, lines  # the take's run, then one a green gate


def test_b_the_first_green_measures_what_the_ingest_did_not(tmp_path):
    """(b), the fork's reading through the real green gate: a record whose
    format part stands in `none` because the command was unset at the take,
    with `format_check` configured afterwards — the first green's prepare
    takes the part at the story's base (it is risable in `none`), measures
    it `exit`, and the gate excuses the inherited failure. Red on the base:
    the prepare did not take the part and the gate failed with the command's
    line."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    record = cycle_read(root, "c-1") or {}
    record["baseline"] = "ingest"
    cycle_write(root, record)
    BL.create(root, "ingest", head=base)  # every part none: nobody measured
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", format_check=EXIT1)  # after the record's take
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["format"].mode == "exit", stored.parts["format"]
    assert stored.parts["format"].at == base
    assert any(one.startswith("format failed at the baseline")
               for one in result["metrics"]["notes"])


def test_e_packet_exit_sentence_through_the_real_close(tmp_path):
    """(e): the ingest decision's packet names, after `- format: exit`, the
    command that failed at the baseline and its exit code, and the report
    key that must be configured before the part can fail a story's gate. A
    part in `none` whose command is unset keeps fix-packet-sections' own
    line. Through the real close, as ``test_survey_upkeep_stages`` closes an
    ingest. The confirm's C1-1: a finding part whose report key IS configured
    — the report unreadable at the base — gets no excuse line, and the tests
    part never does."""
    from tests.unit.survey_plan_project import step_record
    from tests.unit import survey_upkeep_project as sup
    from vsdd.gates.baseline import create, take_job
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    root = sup.make(tmp_path)
    record = run_open(root, workflow="ingest", cycle="_standing",
                      session="sess-fbe", subject="", request="")
    run_id = str(record["id"])
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    create(root, "ingest", head=sup.sb.head_of(root))
    set_keys(root, "commands", format_check=EXIT1)  # and no format_report
    # lint's report key IS configured; the command exits 1 and never writes
    # the report, so the part is measured `exit` with an unreadable report.
    set_keys(root, "commands", lint=EXIT1,
             lint_report="sarif:build/lint.sarif")
    taken = take_job(root, "ingest", sup.sb.head_of(root), wait=180)
    assert taken.get("ok") is True, taken.get("error")
    assert taken["parts"]["format"]["mode"] == "exit", taken["parts"]["format"]
    assert taken["parts"]["lint"]["mode"] == "exit", taken["parts"]["lint"]
    built = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{built['id']}.md").read_text(encoding="utf-8")
    assert "- format: exit" in packet, packet
    assert ("- [commands] format_check failed at the baseline (exit 1); "
            "excused, while format_check exits 1 as it did at the baseline, "
            "at a story's green gate; it ends when format_check first passes "
            "at a story's base or commands.format_report is configured"
            ) in packet, packet
    # C1-1: a finding part in mode exit whose report key is configured (its
    # report unreadable at the base) gets no excuse line — the key stands
    # already, so the sentence would be false.
    assert "- lint: exit" in packet, packet
    assert "- [commands] lint failed at the baseline" not in packet, packet
    assert "until commands.lint_report is configured" not in packet, packet
    # a part in mode exit that passed at the baseline gets no such line, and
    # the tests part (a configured key, an unreadable report) never does
    assert "- not measured: [commands] scan is not set" in packet, packet


def test_packet_tests_part_gets_its_own_exit_line(tmp_path):
    r"""ORCH-1025, turned from the confirm's C1-1 part (2) -- the landed
    test_packet_tests_part_never_gets_the_line, named old then new: the
    tests part measured `exit` 1 -- its report key configured at the take,
    the report never written -- gets a line of its own in the packet, saying
    what the record does at the gates, and never the finding parts'
    sentence, whose report key is untrue of tests. Break: drop the
    sarif-row condition (fbe-19)."""
    from tests.unit.survey_plan_project import step_record
    from tests.unit import survey_upkeep_project as sup
    from vsdd.gates.baseline import create, take_job
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    root = sup.make(tmp_path)
    record = run_open(root, workflow="ingest", cycle="_standing",
                      session="sess-fbe", subject="", request="")
    run_id = str(record["id"])
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    create(root, "ingest", head=sup.sb.head_of(root))
    # the suite exits 1 and its report key names a report the command never
    # writes: the tests part is measured `exit` 1 at the take.
    set_keys(root, "commands", test=EXIT1,
             test_report="junit:build/never.xml")
    taken = take_job(root, "ingest", sup.sb.head_of(root), wait=180)
    assert taken.get("ok") is True, taken.get("error")
    assert taken["parts"]["tests"]["mode"] == "exit", taken["parts"]
    assert taken["parts"]["tests"]["exit"] == 1, taken["parts"]
    # the key is gone when the packet is built: the take records the tests
    # part in `exit`, and the packet's line for it does not ask for a key.
    set_keys(root, "commands", test_report="")
    built = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{built['id']}.md").read_text(encoding="utf-8")
    assert "- tests: exit" in packet, packet
    assert ("- [commands] test failed at the baseline (exit 1) and wrote no "
            "readable report: its failures are excused at the green gate and "
            "the wave gate while the suite exits 1; a story's green gate "
            "measures the part again once it has kept a readable report of "
            "the suite at that story's base") in packet, packet
    # the finding parts' sentence, whose report key is untrue of tests, is
    # never written for the tests part
    assert "excused, while test exits 1" not in packet, packet


WAY_A_LINT_ONE = f"{sys.executable} -c 'import sys; sys.exit(1)'"


def _exit_cmd(code: int) -> str:
    return f"{sys.executable} -c 'import sys; sys.exit({code})'"


def _way_a_project(tmp_path, lint_exit: int, format_exit: int):
    """The sample with `lint` and `format_check` inline commands that exit
    what they are given, and no report key of either. The commands are
    configured on the trunk before the story is admitted, so the take at the
    story's base measures them."""
    root, run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands", lint=_exit_cmd(lint_exit),
             format_check=_exit_cmd(format_exit))
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    return root, run, env



def test_way_a_other_exit_refuses(tmp_path):
    """ORCH-662, way (A): a part in mode `exit` that failed at the base
    excuses its command only while it exits with the status the record
    holds. lint 1 at the base, 3 at the head: the gate refuses with one
    line that keeps the command's line for its beginning and names both
    statuses and the remedy, and no excuse note stands beside it."""
    root, run, env = _way_a_project(tmp_path, 1, 0)
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["lint"]["mode"] == "exit", taken["parts"]
    assert taken["parts"]["lint"]["exit"] == 1, taken["parts"]
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", lint=_exit_cmd(3))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and lint fails another way")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert ("commands.lint failed (exit 3): it exited 1 at the baseline, and another "
            "status is not excused; configure commands.lint_report, which compares "
            "findings by name") in result["failures"], result["failures"]
    notes = result["metrics"]["notes"]
    assert not any(one.startswith("lint failed at the baseline") for one in notes), notes


def test_way_a_format_other_exit_refuses(tmp_path):
    """ORCH-662, way (A), the format part: 1 at the base, 2 at the head —
    another status is a failure of another kind and fails the gate."""
    root, run, env = _way_a_project(tmp_path, 0, 1)
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", format_check=_exit_cmd(2))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and format fails another way")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert ("commands.format_check failed (exit 2): it exited 1 at the baseline, and "
            "another status is not excused; configure commands.format_report, which "
            "compares findings by name") in result["failures"], result["failures"]


def test_way_a_tool_absent_behind_a_runner(tmp_path):
    """ORCH-662, the played world G-tool-absent-behind-a-runner: the lint
    script is absent at the take (the interpreter exits 2, never 126 or
    127), and the story adds a linter that exits 1 on the story's own work.
    The exit 1 is not the exit 2 the record holds: the gate refuses."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands", lint=f"{sys.executable} tools/newlint.py")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["lint"]["mode"] == "exit"
    assert taken["parts"]["lint"]["exit"] == 2, taken["parts"]["lint"]
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tools/newlint.py": "import sys\nsys.exit(1)\n",
                                     "tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter that fails on the story's own work")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert ("commands.lint failed (exit 1): it exited 2 at the baseline, and another "
            "status is not excused; configure commands.lint_report, which compares "
            "findings by name") in result["failures"], result["failures"]


def test_way_a_same_status_still_excused(tmp_path):
    """ORCH-662's bound: the same status at the base and at the head is
    excused as the entry asked, and the excuse's note now says the status
    the excuse holds while."""
    root, run, env = _way_a_project(tmp_path, 1, 1)
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    notes = result["metrics"]["notes"]
    assert any(one == "lint failed at the baseline and has no report: it cannot fail "
               "this gate while it exits 1 as it did at the baseline" for one in notes), notes


def test_judge_recorded_cannot_start_refuses_whatever_the_record_holds():
    """ORCH-812: the two cannot-start codes are judged before the equality,
    whatever the record holds — a record written as exit 127 itself excuses
    nothing (a record taken before the cannot-start rule, or written by
    hand, holds such a part)."""
    def part_with(exit_code):
        return BL.Part(name="lint", mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    itself = BL.judge_findings(part_with(127), exit_code=127, now=None)
    assert itself.failed is True, itself
    assert "cannot start at this gate (exit 127)" in itself.note, itself
    other = BL.judge_findings(part_with(127), exit_code=1, now=None)
    assert other.failed is True, other
    assert "127" in other.note and "1" in other.note, other
    assert "commands.lint_report" in other.note, other
    hundred_twenty_six = BL.judge_findings(part_with(126), exit_code=126, now=None)
    assert hundred_twenty_six.failed is True, hundred_twenty_six
    assert "cannot start at this gate (exit 126)" in hundred_twenty_six.note
    did_not_run = BL.judge_findings(part_with(127), exit_code=-1, now=None)
    assert did_not_run.failed is True, did_not_run
    assert "did not run at this gate" in did_not_run.note, did_not_run
    passed = BL.judge_findings(part_with(127), exit_code=0, now=None)
    assert passed.failed is False and passed.note == "", passed


def test_release_lint_row_recorded_cannot_start_refuses(tmp_path):
    """ORCH-812 at the release gate's lint row: a part written as exit 127
    (the way a record taken before the rule holds it) excuses nothing — a
    head exit of 127 refuses with the cannot-start sentence, a head exit of
    1 refuses with both statuses named."""
    import importlib

    from tests.unit import release_project
    from vsdd.config import load
    from vsdd.gates import gate_release

    ns = release_project.make(tmp_path, commands={"lint": EXIT1})
    _take_ingest(ns.root, ns.base)
    _write_record_exit(ns.root, "lint", 127)
    release_project.set_cycle_baseline(ns, "ingest")
    target = next(target for _table, row, target in gate_release.ROWS
                  if row == "lint")
    module_name, attribute = target.split(":")
    check = getattr(importlib.import_module(module_name), attribute)
    scope = SimpleNamespace(root=ns.root, cycle=ns.cycle, tree=ns.root,
                            config=load(ns.root / ".factory" / "factory.toml"),
                            baseline_name="ingest", repo="", subject="the-release")
    itself = check.judge(scope, {"lint": SimpleNamespace(code=127, cwd=".",
                                                         seconds=0.0)})
    assert itself.failures, itself.failures
    assert "cannot start at this gate (exit 127)" \
        in str(itself.metrics["baseline_note"]), itself.metrics
    other = check.judge(scope, {"lint": SimpleNamespace(code=1, cwd=".",
                                                        seconds=0.0)})
    assert other.failures, other.failures
    note = str(other.metrics["baseline_note"])
    assert "127" in note and "1" in note, note


def test_judge_tests_exit_rules():
    """ORCH-683, the judge's arms for the tests part in mode `exit`: the
    excuse holds for the recorded status alone, named by the caller; 0
    passes with no note; the two cannot-start codes refuse before the
    equality, whatever the record holds; a did-not-run value refuses; a
    caller that hands no status (the wave gate's own call) is answered by
    the recorded status alone, refused at the two codes, and the remedy it
    reads is the wave gate's sentence, which names no step (the fifth
    round's (Z3) way (c)); and a part that passed — its record reads exit 0
    after the re-measure's pass — is compared as an empty list, where a case
    that fails twice is new."""
    def part_with(exit_code):
        return BL.Part(name="tests", mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    excused = BL.judge_tests(part_with(1), ["case-a", "case-b"], own=["case-a"],
                             exit_code=1)
    assert excused.new == ["case-a"], excused
    assert "while it exits 1 as it did at the baseline" in excused.note, excused
    other = BL.judge_tests(part_with(1), ["case-a", "case-b"], own=["case-a"],
                           exit_code=2)
    assert other.new == ["case-a", "case-b"], other
    assert "1" in other.note and "2" in other.note, other
    assert WAVE_TEST_REMEDY in other.note
    cannot_start = BL.judge_tests(part_with(1), ["case-a"], own=["case-a"],
                                  exit_code=127)
    assert cannot_start.new == ["case-a"], cannot_start
    assert "cannot start at this gate (exit 127)" in cannot_start.note
    did_not_run = BL.judge_tests(part_with(1), ["case-a"], own=["case-a"],
                                 exit_code=-1)
    assert did_not_run.new == ["case-a"], did_not_run
    assert "did not run at this gate, or was killed by signal 1" in did_not_run.note
    killed_eleven = BL.judge_tests(part_with(1), ["case-a"], own=["case-a"],
                                   exit_code=-11)
    assert killed_eleven.new == ["case-a"], killed_eleven
    assert "killed by signal 11" in killed_eleven.note, killed_eleven
    standing = BL.judge_tests(part_with(1), ["case-a", "case-b"], own=["case-a"])
    assert standing.new == ["case-a"], standing
    assert "cannot fail this gate" in standing.note, standing
    recorded_127 = BL.judge_tests(part_with(127), ["case-a", "case-b"], own=["case-a"])
    assert recorded_127.new == ["case-a", "case-b"], recorded_127
    assert "cannot start at this gate (exit 127)" in recorded_127.note
    recorded_127_seen = BL.judge_tests(part_with(127), ["case-a"], own=["case-a"],
                                       exit_code=127)
    assert recorded_127_seen.new == ["case-a"], recorded_127_seen
    assert "cannot start at this gate (exit 127)" in recorded_127_seen.note
    passed = BL.judge_tests(part_with(0), ["case-a"], second=["case-a"])
    assert passed.new == ["case-a"], passed


def test_wave_tests_part_recorded_cannot_start_refuses(tmp_path):
    """ORCH-683 through the wave gate: a record whose tests part is written
    as exit 127 (a record taken before the rule holds it) excuses nothing —
    a head suite that fails on a case of no one's refuses with the two
    statuses and the remedy named (the fourth round's (Y3) hands the wave
    gate's suite status to the judge, so the recorded 127 is refused as
    another status than the suite's present 1). Red on the mark: the judge
    excused the part at any recorded status."""
    from tests.cross.test_baseline__gate_wave import _work
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    _write_record_exit(ns.root, "tests", 127, mode="exit")
    wave_project.deliver(ns, STORY, {"tally/test_extra.py": "def test_the_extra_case_fails():\n"
                                    "    assert False, 'the failure of the head'\n"},
                         message="the head's extra failing test")
    output = _work(ns, baseline_head)
    assert output.get("passed") is False, output.get("failures")
    assert any("the suite fails on what the baseline does not list" in str(one)
               for one in output.get("failures") or []), output.get("failures")
    assert "tests exited 127 at the baseline and 1 at this gate, and another " \
        "status is not excused" in json.dumps(output, default=str), output


def test_judge_exit_values_answer_as_the_ruling_names():
    """The judge's arms, in isolation: the recorded status excuses; 0 passes
    with no excuse note; another non-zero status refuses; a death by signal
    (a negative value but the runners' -1) refuses with the signal named; a
    value that is no exit status at all (None, or the runners' -1) is
    refused, its sentence true of a command that did not run (ORCH-811, the
    ruling (R1) of 2026-12-06: the excuse the second round pinned for None
    and -1 is brought level — its old form held ``unasked.failed is False
    and unasked.note == excused.note`` and the same for ``sentinel``)."""
    def part_with(exit_code):
        return BL.Part(name="lint", mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    excused = BL.judge_findings(part_with(1), exit_code=1, now=None)
    assert excused.failed is False
    assert "cannot fail this gate" in excused.note
    assert "while it exits 1 as it did at the baseline" in excused.note
    passed = BL.judge_findings(part_with(1), exit_code=0, now=None)
    assert passed.failed is False and passed.note == ""
    refused = BL.judge_findings(part_with(1), exit_code=3, now=None)
    assert refused.failed is True
    assert "1" in refused.note and "3" in refused.note
    assert "commands.lint_report" in refused.note
    killed = BL.judge_findings(part_with(1), exit_code=-11, now=None)
    assert killed.failed is True, killed
    assert "killed by signal 11" in killed.note, killed
    assert "commands.lint_report" in killed.note, killed
    terminated = BL.judge_findings(part_with(1), exit_code=-15, now=None)
    assert terminated.failed is True
    assert "killed by signal 15" in terminated.note, terminated
    unasked = BL.judge_findings(part_with(1), exit_code=None, now=None)
    assert unasked.failed is True, unasked
    assert "did not run at this gate, or was killed by signal 1" in unasked.note, unasked
    assert "commands.lint_report" in unasked.note, unasked
    sentinel = BL.judge_findings(part_with(1), exit_code=-1, now=None)
    assert sentinel.failed is True, sentinel
    assert "did not run at this gate, or was killed by signal 1" in sentinel.note, sentinel
    assert "commands.lint_report" in sentinel.note, sentinel


def test_measure_says_what_the_command_said(tmp_path):
    """Ruling (6): the part's reason keeps what the command said at the base
    — the last non-empty line of its output, on one line — so the packet can
    quote it where no exit status tells whether the tool ran."""
    sayer = ("import sys\nprint('the pomodoro is ripe')\n"
             "import sys as s; s.exit(1)\n")
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "sayer.py").write_text(sayer, encoding="utf-8")
    _commit_all(root, "the sayer")
    set_keys(root, "commands", lint=f"{sys.executable} tools/sayer.py")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    lint = taken["parts"]["lint"]
    assert lint["mode"] == "exit" and lint["exit"] == 1, lint
    assert "the command said: the pomodoro is ripe" in lint["reason"], lint


SEGVR = """\
import os, signal
os.kill(os.getpid(), signal.SIGSEGV)
"""


def test_signal_death_at_the_head_refuses(tmp_path):
    """ORCH-662 (1), the negative values: behind a runner that execs its
    command (`exec` in the configured line), a command killed by a signal
    surfaces as a negative returncode, and a negative value is no exit
    status the record could hold — the recorded 1 excuses no SIGSEGV at the
    head, the gate refuses, and the note names the signal. Red on the mark:
    the judge excused every value that is no positive status."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
    (tools / "segv.py").write_text(SEGVR, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "the tools and the codebase's debt")
    set_keys(root, "commands",
             lint=f"exec {sys.executable} tools/flagger.py lint")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["lint"]["mode"] == "exit", taken["parts"]["lint"]
    assert taken["parts"]["lint"]["exit"] == 1, taken["parts"]["lint"]
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", lint=f"exec {sys.executable} tools/segv.py")
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter killed by a signal")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert any(one.startswith("commands.lint failed (exit -11)")
               for one in result["failures"]), result["failures"]
    # ORCH-813 (2), the ruling (R2) of 2026-12-06: the line says what the
    # note says — killed by signal 11 — and never calls the signal a status.
    lines = [one for one in result["failures"]
             if one.startswith("commands.lint failed (exit -11)")]
    assert any("killed by signal 11" in one for one in lines), lines
    assert not any("another status" in one for one in lines), lines
    notes = result["metrics"]["notes"]
    assert any("killed by signal 11" in one for one in notes), notes
    assert not any(one.startswith("lint failed at the baseline")
                   for one in notes), notes


SIGHUP_DEATH = """\
import os, signal
signal.signal(signal.SIGHUP, signal.SIG_DFL)
os.kill(os.getpid(), signal.SIGHUP)
"""

SIGKILL_DEATH = """\
import os, signal
os.kill(os.getpid(), signal.SIGKILL)
"""

SIGTERM_DEATH = """\
import os, signal
signal.signal(signal.SIGTERM, signal.SIG_DFL)
os.kill(os.getpid(), signal.SIGTERM)
"""


def test_green_exec_signal_one_refuses(tmp_path):
    """ORCH-811 (4): behind `exec`, a linter killed by signal 1 comes back
    as the runner's did-not-run value -1, and -1 is no exit status the
    record could hold — the recorded 1 excuses no SIGHUP at the head, the
    gate refuses with the command's line, and the note is true of a command
    that did not run. Red on the mark: the judge excused -1 with the
    excuse's note."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
    (tools / "hangup.py").write_text(SIGHUP_DEATH, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "the tools and the codebase's debt")
    set_keys(root, "commands",
             lint=f"exec {sys.executable} tools/flagger.py lint")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["lint"]["exit"] == 1, taken["parts"]["lint"]
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", lint=f"exec {sys.executable} tools/hangup.py")
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter killed by signal 1")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert any(one.startswith("commands.lint failed (exit -1)")
               for one in result["failures"]), result["failures"]
    notes = result["metrics"]["notes"]
    assert any("did not run at this gate, or was killed by signal 1" in one
               for one in notes), notes
    assert not any(one.startswith("lint failed at the baseline")
                   for one in notes), notes


def test_refusal_line_negative_says_the_note(tmp_path):
    """ORCH-813 (2), the ruling (R2) of 2026-12-06: the refusal's one line
    at the green gate still begins `commands.<key> failed (exit N)` and, for
    a negative value, says what the note says — a death by signal, or a
    command that did not run — never `another status`. Red on the mark: the
    line called a signal a status."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
    (tools / "hangup.py").write_text(SIGHUP_DEATH, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "the tools and the codebase's debt")
    set_keys(root, "commands",
             lint=f"exec {sys.executable} tools/flagger.py lint")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands", lint=f"exec {sys.executable} tools/hangup.py")
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter killed by signal 1")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    lines = [one for one in result["failures"]
             if one.startswith("commands.lint failed (exit -1)")]
    assert lines, result["failures"]
    assert any("did not run at this gate, or was killed by signal 1" in one
               for one in lines), lines
    assert not any("another status" in one for one in lines), lines


def test_lint_signal_shape_says_the_note(tmp_path):
    """ORCH-1803's closing pair at the findings row: the take records lint
    1, and the head's linter dies by SIGTERM behind the shell — the lane's
    ``/bin/sh -c`` answers 143, the shell's shape of the same death. The
    lint's command ends ``; exit $?`` so its last command is a builtin and
    no shell runs the program in the shell's own place: a lone simple
    command is exec'd there, and the runner reads -15 where the shell's
    fork reads 143 (dash and Apple's bash 3.2 differ on it). The refusal's
    line says what the judge's note says (killed by signal 15 at this
    gate), never `another status` — the ruling (R2) of 2026-12-06 holds
    for both shapes of a death by signal. Red on the mark: the line's
    clause read the sign alone, and called the death another status."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
    (tools / "termself.py").write_text(SIGTERM_DEATH, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "the tools and the codebase's debt")
    set_keys(root, "commands",
             lint=f"{sys.executable} tools/flagger.py lint")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    set_keys(root, "commands",
             lint=f"{sys.executable} tools/termself.py; exit $?")
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter killed by signal 15")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    lines = [one for one in result["failures"]
             if one.startswith("commands.lint failed (exit 143)")]
    assert lines, result["failures"]
    assert any("lint was killed by signal 15 at this gate" in one
               for one in lines), lines
    assert not any("another status" in one for one in lines), lines


def test_measure_signal_death_at_the_base_not_measured(tmp_path):
    """ORCH-811, the third round's closing rule: a negative value is never a
    status. A linter killed by signal 1 behind `exec` at the base is no
    measure — the part stays `none` with the reason that says so — and the
    same death at the head is no longer excused by a record that holds -1:
    the gate refuses with the command's line, as the base refused. Red on
    the r3 mark: the take wrote {mode exit, exit -1} and the gate passed."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "hangup.py").write_text(SIGHUP_DEATH, encoding="utf-8")
    _commit_all(root, "the killer")
    set_keys(root, "commands", lint=f"exec {sys.executable} tools/hangup.py")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    lint = taken["parts"]["lint"]
    assert lint["mode"] == "none", lint
    assert "was killed by signal 1 at the base: not measured" in lint["reason"], lint
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter killed by signal 1 again")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert any(one.startswith("commands.lint failed (exit -1)")
               for one in result["failures"]), result["failures"]


def test_measure_sigkill_at_the_base_not_measured(tmp_path):
    """ORCH-811, the third round's closing rule, signal 9: a linter killed by
    SIGKILL at the base is no measure — the part stays `none`, the reason
    names the signal — and the same death at the head is not excused: the
    gate refuses with `commands.lint failed (exit -9)`. Red on the r3 mark:
    the take recorded -9 and the judge excused the same value."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "killnine.py").write_text(SIGKILL_DEATH, encoding="utf-8")
    _commit_all(root, "the killer")
    set_keys(root, "commands", lint=f"exec {sys.executable} tools/killnine.py")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    lint = taken["parts"]["lint"]
    assert lint["mode"] == "none", lint
    assert "was killed by signal 9 at the base: not measured" in lint["reason"], lint
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a linter killed by signal 9 again")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert any(one.startswith("commands.lint failed (exit -9)")
               for one in result["failures"]), result["failures"]


def test_judge_negative_record_excuses_nothing():
    """ORCH-811, the third round's closing rule (b): a negative value is
    never a status, so a record written before the take's rule holds one
    excuses nothing — in judge_findings, and in judge_tests when a status is
    handed, the refusal is given before the equality: -1 with the
    did-not-run sentence said of the baseline (the fourth round names a
    recorded negative a death at the baseline), any other negative with the
    signal named. 0 passes with no note whatever the record holds."""
    def part_with(name, exit_code):
        return BL.Part(name=name, mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    minus_one = BL.judge_findings(part_with("lint", -1), exit_code=-1, now=None)
    assert minus_one.failed is True, minus_one
    assert "did not run at this gate, or was killed by signal 1" in minus_one.note, minus_one
    assert "commands.lint_report" in minus_one.note, minus_one
    killed = BL.judge_findings(part_with("lint", -9), exit_code=-9, now=None)
    assert killed.failed is True, killed
    assert "killed by signal 9" in killed.note, killed
    tests_one = BL.judge_tests(part_with("tests", -1), ["case-a", "case-b"],
                               own=["case-a"], exit_code=-1)
    assert tests_one.new == ["case-a", "case-b"], tests_one
    # the fourth round (Y2's companion): the recorded negative is named a
    # death at the baseline, so the did-not-run sentence is said of the
    # baseline, not of this gate.
    assert "did not run at the baseline, or was killed by signal 1" in tests_one.note, tests_one
    tests_nine = BL.judge_tests(part_with("tests", -9), ["case-a"], own=["case-a"],
                                exit_code=-9)
    assert tests_nine.new == ["case-a"], tests_nine
    assert "killed by signal 9" in tests_nine.note, tests_nine
    passed = BL.judge_findings(part_with("lint", -1), exit_code=0, now=None)
    assert passed.failed is False and passed.note == "", passed


def test_wave_record_holding_a_negative_refuses(tmp_path, monkeypatch):
    """ORCH-811, the third round's closing rule (b) at the wave gate: a
    record taken before the take's rule holds lint as {mode exit, exit -1};
    a lane's did-not-run answer is no longer excused by the equality — the
    wave refuses with the did-not-run sentence. Red on the r3 mark: the
    judge excused the equal value."""
    from tests.cross.test_baseline__gate_wave import _work
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.gates import treejob

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    _write_record_exit(ns.root, "lint", -1)
    wave_project.deliver(ns, STORY, {}, message="keep the head as it stands")
    real = treejob._run_lanes

    def lanes(ctx, scope, plan_path, plan):
        timings = real(ctx, scope, plan_path, plan)
        if "lint" in timings:
            timings["lint"] = dict(timings["lint"], code=-1)
        return timings

    monkeypatch.setattr(treejob, "_run_lanes", lanes)
    output = _work(ns, baseline_head)
    checks = (output.get("metrics") or {}).get("checks") or {}
    lint = checks.get("lint") or {}
    assert output.get("passed") is False, output.get("failures")
    assert any("lint" in str(one) for one in output.get("failures") or [])
    assert lint.get("baseline") == "applied", lint
    assert "did not run at this gate, or was killed by signal 1" \
        in str(lint.get("baseline_note")), lint
    assert "cannot fail this gate" not in str(lint.get("baseline_note")), lint


@pytest.mark.parametrize("head_exit,ruled", [(2, "refuses"), (127, "refuses"),
                                             (1, "excused")])
def test_green_tests_exit_status_rules(tmp_path, head_exit, ruled):
    """ORCH-683, the third round's check: the green gate hands the suite's
    present exit to the judge (`exit_code=codes.get("test")`), and the three
    rules answer at this gate. The base suite crashes ({\"cases\": \"not a
    list\"}: exit 1, no report), so the record holds {mode exit, exit 1}; at
    the head the story's own test passes and Suite::test_stranger fails —
    another status (2) refuses with the refusal's own line beside the bare
    `failed:` lines, naming both statuses and the remedy (the check's part
    3); 127 refuses with the cannot-start sentence; the recorded status is
    excused."""
    root, _run, env = make(tmp_path, admit=False, base_suite={"cases": "not a list"})
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == 1, tests_part
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=head_exit))},
                              "the head: the own test passes, a stranger fails")
    code, result, _err = green(root, run, env)
    if ruled == "excused":
        assert code == 0 and result["passed"] is True, result["failures"]
        assert any("while it exits 1 as it did at the baseline" in one
                   for one in result["metrics"]["notes"]), result["metrics"]
        assert "failed: tests.mod::Suite::test_stranger" not in result["failures"], \
            result["failures"]
        return
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    if head_exit == 2:
        assert ("commands.test failed (exit 2): tests exited 1 at the baseline and 2 "
                "at this gate, and another status is not excused; "
                + GREEN_TEST_REMEDY) in result["failures"], \
            result["failures"]
        assert any("tests exited 1 at the baseline and 2 at this gate" in one
                   for one in result["metrics"]["notes"]), result["metrics"]
    else:
        assert "cannot start at this gate (exit 127)" in json.dumps(result, default=str), \
            result


def test_green_recorded_signal_shape_gets_the_line(tmp_path):
    """ORCH-1803's closing pair at the green gate's own line: the record's
    tests part holds the shell's shape of a death by signal (137, SIGKILL),
    the head's suite ends 137 again, and a case the record does not list
    fails — the verdict keeps the new case, and the refusal's own line
    (`commands.test failed (exit 137): tests was killed by signal 9 at the
    baseline, and that is not excused`) stands among the failures, not in
    metrics.notes alone. Red on the mark: the line's clause read the sign
    alone, so the same-shape head kept the note in metrics.notes alone."""
    root, _run, env = make(tmp_path, admit=False, base_suite={"cases": "not a list"})
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    record_path = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    data = json.loads(record_path.read_text(encoding="utf-8"))
    assert data["baseline"]["parts"]["tests"]["mode"] == "exit", data["baseline"]
    data["baseline"]["parts"]["tests"]["exit"] = 137
    record_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=137))},
                              "the head: a stranger fails, the suite dies by 9 again")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    lines = [one for one in result["failures"]
             if one.startswith("commands.test failed (exit 137)")]
    assert lines, result["failures"]
    assert any("tests was killed by signal 9 at the baseline, and that is not "
               "excused" in one for one in lines), lines


def test_unreadable_report_says_what_the_command_said(tmp_path):
    """ORCH-662 (2): the unreadable-report branch of the measure keeps what
    the command said at the base too — the report key is configured, the
    command prints a line, exits 1 and writes no report, and the part's
    reason ends with the quote. Break: drop the branch's quote."""
    sayer = ("import sys\nprint('the ledger burns quietly')\n"
             "import sys as s; s.exit(1)\n")
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "sayer.py").write_text(sayer, encoding="utf-8")
    _commit_all(root, "the sayer")
    set_keys(root, "commands", lint=f"{sys.executable} tools/sayer.py",
             lint_report="sarif:build/lint.sarif")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    lint = taken["parts"]["lint"]
    assert lint["mode"] == "exit" and lint["exit"] == 1, lint
    assert lint["reason"].endswith(
        "; the command said: the ledger burns quietly"), lint


WAVE_FLAGGER = """\
import json, sys
sys.exit(json.loads(open("flag.json", encoding="utf-8").read())["lint"])
"""


def _wave_project_with_baseline(tmp_path, approve: bool = True):
    """The real `gate ingest` writes the record — `lint` a flagger that exits
    1 at the ingest's commit, no `lint_report` — through the way the
    report-taker's wave play and the landed helpers of
    ``test_baseline__gate_wave`` reach both. With ``approve`` false the
    specification is left unapproved, so the ingest's gate answers a second
    call too (the remedy of a recorded negative runs through it)."""
    import io
    import subprocess

    from tests.cross.test_baseline__gate_wave import _head
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from tests.unit.story_ready import write_caller
    from vsdd.cli import dispatch
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest
    from vsdd.state.runs import run_open

    ns = wave_project.make(tmp_path, [STORY], name="baselined")
    wave_project.deliver(ns, STORY, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "tools/flagger.py": WAVE_FLAGGER,
                                     "flag.json": json.dumps({"lint": 1})})
    wave_project.set_keys(ns.root, "commands", build="",
                          lint=f"{sys.executable} tools/flagger.py lint",
                          test=f"{sys.executable} tools/junit_runner.py",
                          test_report="junit:build/junit.xml")
    record = cycle_read(ns.root, ns.cycle)
    record["baseline"] = "ingest"
    cycle_write(ns.root, record)
    tracked = subprocess.run(["git", "ls-tree", "-r", "--name-only", "develop"],
                             cwd=ns.root, capture_output=True, text=True,
                             check=True).stdout.split()
    analysis = ns.root / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True, exist_ok=True)
    cited = "\n".join(f"- `{one}`" for one in sorted(tracked))
    (analysis / "overview.md").write_text(
        "# Codebase overview\n\n" + cited + "\n- `.factory/analysis/codebase/overview.md`\n",
        encoding="utf-8")
    digest, files = spec_digest(ns.root)
    decision_open(ns.root, cycle=ns.cycle, kind="spec", packet="# the specification",
                  digest=digest, files=files)
    ingest_run = run_open(ns.root, workflow="ingest", cycle=ns.cycle,
                          session="sess-fbe-wave", subject="", request="")

    def ingest_once():
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(ns.root), "gate", "ingest", "--run", ingest_run["id"],
             "--wait", "540", "--json"],
            stdout=out, stderr=err, stdin_tty=True,
            environ={"HOME": str(tmp_path), "VSDD_CALLER": write_caller(ns.root)})
        answer = json.loads(out.getvalue()) if out.getvalue().strip() else {}
        return code, answer

    for _attempt in range(4):
        code, ingest = ingest_once()
        if code != 0 or ingest.get("state") != "pending":
            break
    assert code == 0, ingest
    if approve:
        settle_decision(ns.root, f"spec@{ns.cycle}", "approve", [], "", "the clerk")
    stored = BL.load(ns.root, ns.cycle)
    assert stored.parts["lint"].mode == "exit", stored.parts["lint"]
    assert stored.parts["lint"].exit == 1, stored.parts["lint"]
    return ns, _head(ns.root)


@pytest.mark.parametrize("head_flag,expect_pass,note_word", [
    (127, False, "cannot start at this gate"),
    (126, False, "cannot start at this gate"),
    (1, True, "while it exits 1 as it did at the baseline"),
])
def test_wave_judges_the_head_status(tmp_path, head_flag, expect_pass, note_word):
    """ORCH-663 at the wave gate: the head's rule for a command that cannot
    start (126, 127) and way (A)'s status equality stand at the wave gate as
    at the green gate, because the wave asks the same judge; the same status
    is excused with the excuse's note in `baseline_note`."""
    import subprocess

    from tests.cross.test_baseline__gate_wave import _work

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    (ns.root / "flag.json").write_text(json.dumps({"lint": head_flag}),
                                       encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=ns.root, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "the lint of the wave's head"],
                   cwd=ns.root, capture_output=True)
    output = _work(ns, baseline_head)
    checks = (output.get("metrics") or {}).get("checks") or {}
    lint = checks.get("lint") or {}
    assert bool(output.get("passed")) is expect_pass, output.get("failures")
    assert lint.get("baseline") == "applied", lint
    assert lint.get("exit") == head_flag, lint
    if expect_pass:
        assert lint.get("passed") is True, lint
        assert note_word in str(lint.get("baseline_note")), lint
    else:
        assert any("lint" in str(one) for one in output.get("failures") or [])
        assert note_word in str(lint.get("baseline_note")), lint


@pytest.mark.parametrize("world", ["lanes-left-no-result", "lanes-say-minus-one"])
def test_wave_lanes_did_not_run_refuses(tmp_path, world, monkeypatch):
    """ORCH-811 (1), (2) at the wave gate, the report-taker's play as the
    model: the real `gate ingest` writes the record (lint exit 1, no report
    key), then the wave gate's own work judges lint whose lane left no
    result, or answered the runner's did-not-run -1 — the judge refuses (a
    tool that did not run is not excused), so the wave refuses and the
    check's note says so. Red on the mark: the judge excused -1."""
    from tests.cross.test_baseline__gate_wave import _work
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.gates import treejob

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    wave_project.deliver(ns, STORY, {}, message="keep the head at lint 1")
    seen = {}
    real = treejob._run_lanes

    def lanes(ctx, scope, plan_path, plan):
        timings = real(ctx, scope, plan_path, plan)
        seen["names"] = sorted(timings)
        if world == "lanes-left-no-result":
            timings.pop("lint", None)
        elif "lint" in timings:
            timings["lint"] = dict(timings["lint"], code=-1)
        return timings

    monkeypatch.setattr(treejob, "_run_lanes", lanes)
    output = _work(ns, baseline_head)
    checks = (output.get("metrics") or {}).get("checks") or {}
    lint = checks.get("lint") or {}
    assert output.get("passed") is False, output.get("failures")
    assert any("lint" in str(one) for one in output.get("failures") or [])
    assert lint.get("baseline") == "applied", lint
    assert "did not run at this gate, or was killed by signal 1" \
        in str(lint.get("baseline_note")), lint
    assert "cannot fail this gate" not in str(lint.get("baseline_note")), lint


def test_release_lint_row_judges_the_head_status(tmp_path):
    """ORCH-663 at the release gate's lint row — the wave gate's own check
    object, `("baseline", "lint", _WAVE["lint"])` — through the release
    sample's builders: the take records lint exit 1 (no `lint_report`); the
    row refuses a head exit of 126 and 127, and excuses the same status."""
    import importlib

    from tests.unit import release_project
    from vsdd.config import load
    from vsdd.gates import gate_release

    ns = release_project.make(tmp_path, commands={"lint": EXIT1})
    taken = _take_ingest(ns.root, ns.base)
    assert taken["parts"]["lint"]["mode"] == "exit", taken["parts"]
    release_project.set_cycle_baseline(ns, "ingest")
    target = next(target for _table, row, target in gate_release.ROWS
                  if row == "lint")
    assert target == "vsdd.gates.gate_wave:_LINT", target
    module_name, attribute = target.split(":")
    check = getattr(importlib.import_module(module_name), attribute)
    scope = SimpleNamespace(root=ns.root, cycle=ns.cycle, tree=ns.root,
                            config=load(ns.root / ".factory" / "factory.toml"),
                            baseline_name="ingest", repo="", subject="the-release")
    same = check.judge(scope, {"lint": SimpleNamespace(code=1, cwd=".", seconds=0.0)})
    assert not same.failures, same.failures
    assert "while it exits 1 as it did at the baseline"         in str(same.metrics["baseline_note"]), same.metrics
    for code in (126, 127):
        outcome = check.judge(scope, {"lint": SimpleNamespace(code=code, cwd=".",
                                                              seconds=0.0)})
        assert any("lint" in str(one) for one in outcome.failures), outcome.failures
        assert "cannot start at this gate"             in str(outcome.metrics["baseline_note"]), outcome.metrics


def test_release_lint_row_did_not_run_refuses(tmp_path):
    """ORCH-811 (3): at the release gate's lint row (the wave gate's own
    check object), a head code of -1 — the runner's word for a command the
    lanes left no result for or could not start — and a head with no lint
    outcome at all are refused with the judge's did-not-run sentence. Red on
    the mark: the judge excused -1 with the excuse's note."""
    import importlib

    from tests.unit import release_project
    from vsdd.config import load
    from vsdd.gates import gate_release

    ns = release_project.make(tmp_path, commands={"lint": EXIT1})
    _take_ingest(ns.root, ns.base)
    release_project.set_cycle_baseline(ns, "ingest")
    target = next(target for _table, row, target in gate_release.ROWS
                  if row == "lint")
    module_name, attribute = target.split(":")
    check = getattr(importlib.import_module(module_name), attribute)
    scope = SimpleNamespace(root=ns.root, cycle=ns.cycle, tree=ns.root,
                            config=load(ns.root / ".factory" / "factory.toml"),
                            baseline_name="ingest", repo="", subject="the-release")
    for ran in ({"lint": SimpleNamespace(code=-1, cwd=".", seconds=0.0)}, {}):
        outcome = check.judge(scope, ran)
        assert outcome.failures, ran
        assert "did not run at this gate, or was killed by signal 1" \
            in str(outcome.metrics["baseline_note"]), outcome.metrics
        assert "cannot fail this gate" \
            not in str(outcome.metrics["baseline_note"]), outcome.metrics


def test_the_packet_names_the_gates_that_judge_the_excuse():
    """The packet's per-part width, held against the gates' own tables — the
    green gate's commands (gatelib.GREEN_COMMANDS), the wave gate's CHECKS
    and the release gate's ROWS -: naming a gate that does not judge the part
    with the excuse fails here, and so does dropping one that does."""
    from vsdd.gates import gate_release, gate_wave
    from vsdd.gates.gatelib import GREEN_COMMANDS
    from vsdd.state.surveys.row_ingest_packet import _excuse_width

    wave_rows = {name for name, _target in gate_wave.CHECKS}
    assert "lint" in wave_rows
    assert "format" not in wave_rows and "scan" not in wave_rows
    release_rows = {(table, row) for table, row, _target in gate_release.ROWS}
    assert ("baseline", "lint") in release_rows
    assert ("baseline", "scan") in release_rows
    assert ("baseline", "format") not in release_rows
    # the green gate's own commands: lint and format_check run there, scan
    # never does (ORCH-664, the confirm's measure) — and the widths agree.
    assert "lint" in GREEN_COMMANDS and "format_check" in GREEN_COMMANDS
    assert "scan" not in GREEN_COMMANDS
    assert _excuse_width("lint", "lint") == (
        "a story's green gate, the wave gate and the release gate's lint row")
    assert _excuse_width("format", "format_check") == "a story's green gate"
    # scan: no gate excuses it while its key is unset — the green gate does
    # not run the command, and the release gate's scan row (the exit-alone
    # check, not the wave gate's object) lets a non-zero exit fail.
    assert _excuse_width("scan", "scan") == ""


def test_the_release_scan_row_lets_the_exit_decide(tmp_path):
    """The width's scan side, measured: at the release gate's scan row a part
    that stands excused is judged by the exit alone where no report is
    readable — the excuse reaches no scan part whose report key is unset."""
    from tests.unit import release_project
    from vsdd.config import load
    from vsdd.gates.checks import scan

    ns = release_project.make(tmp_path, commands={"scan": _exit_cmd(1)})
    taken = _take_ingest(ns.root, ns.base)
    assert taken["parts"]["scan"]["mode"] == "exit", taken["parts"]
    assert taken["parts"]["scan"]["exit"] == 1, taken["parts"]
    release_project.set_cycle_baseline(ns, "ingest")
    scope = SimpleNamespace(root=ns.root, cycle=ns.cycle, tree=ns.root,
                            config=load(ns.root / ".factory" / "factory.toml"),
                            baseline_name="ingest", repo="", subject="the-release")
    outcome = scan.CHECK.judge(scope, {"scan": SimpleNamespace(code=2, cwd=".",
                                                               seconds=0.0)})
    assert any("commands.scan failed (exit 2)" in str(one)
               for one in outcome.failures), outcome.failures


def test_packet_quotes_what_the_command_said(tmp_path):
    """ORCH-664 (3), the packet's quote of what the command said at the base,
    through the real close: a lint that prints a line and exits 1 with no
    report key — its line ends with the quote — and a scan that exits 1, whose
    line says that no gate excuses it. Break: `_said_of` answers ''."""
    from tests.unit.survey_plan_project import step_record
    from tests.unit import survey_upkeep_project as sup
    from vsdd.gates.baseline import create, take_job
    from vsdd.state.runs import run_open
    from vsdd.state.surveys import ingest as ingest_frame
    from vsdd.state.surveys.packet import open_unit_decision

    root = sup.make(tmp_path)
    record = run_open(root, workflow="ingest", cycle="_standing",
                      session="sess-fbe", subject="", request="")
    run_id = str(record["id"])
    step_record(root, run_id, "synthesis", workflow="ingest", status="done",
                summary="the recovered shape")
    step_record(root, run_id, "security", workflow="ingest", status="done",
                data={"findings": []})
    sayer = ("import sys\nprint('the ledger burns quietly')\n"
             "import sys as s; s.exit(1)\n")
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    sayer_path = tools / "sayer.py"
    sayer_path.write_text(sayer, encoding="utf-8")
    set_keys(root, "commands", lint=f"{sys.executable} {sayer_path}",
             scan=_exit_cmd(1))
    create(root, "ingest", head=sup.sb.head_of(root))
    taken = take_job(root, "ingest", sup.sb.head_of(root), wait=180)
    assert taken.get("ok") is True, taken.get("error")
    assert taken["parts"]["lint"]["mode"] == "exit", taken["parts"]
    assert taken["parts"]["scan"]["mode"] == "exit", taken["parts"]
    built = open_unit_decision(
        root, cycle="_standing", kind="spec", unit="",
        detail={"summary": "the recovered baseline is ready to approve"},
        frame=ingest_frame)
    packet = (root / ".factory" / "cycles" / "_standing" / "decisions"
              / f"{built['id']}.md").read_text(encoding="utf-8")
    assert ("- [commands] lint failed at the baseline (exit 1); excused, "
            "while lint exits 1 as it did at the baseline, at a story's green "
            "gate, the wave gate and the release gate's lint row; it ends "
            "when lint first passes at a story's base or "
            "commands.lint_report is configured; the command said at the "
            "base: the ledger burns quietly") in packet, packet
    assert ("- [commands] scan failed at the baseline (exit 1); no gate "
            "excuses it: the green gate does not run commands.scan, and the "
            "release gate's scan row fails on a non-zero exit while no report "
            "is readable") in packet, packet
    assert "excused, while scan" not in packet, packet


def test_excuse_ends_when_part_first_passes(tmp_path):
    """ORCH-664 (1), the played world G-paid-then-fails: lint exits 1 at the
    ingest's commit (the record: exit 1); the trunk pays the debt before the
    story is admitted (lint exits 0 at the story's base — the green gate's
    prepare re-measures the excused part there); the story's own work makes
    lint exit 1 again. The gate refuses, and the record reads exit 0 at the
    story's base."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "the flagger and the codebase's debt")
    ingest_head = story_base_of(root)
    set_keys(root, "commands", lint=f"{sys.executable} tools/flagger.py lint")
    _take_ingest(root, ingest_head)
    (root / "flag.json").write_text(json.dumps({"lint": 0}), encoding="utf-8")
    _commit_all(root, "the debt is paid on the trunk")
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    gate_project.commit_story(root, {"flag.json": json.dumps({"lint": 1}),
                                     "tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, and a lint failure of the story's own")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "commands.lint failed (exit 1)" in result["failures"], result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["lint"].exit == 0, stored.parts["lint"]
    assert stored.parts["lint"].at == base, stored.parts["lint"]


def story_base_of(root):
    """The commit the story will sit on: the integration head now."""
    import subprocess

    return subprocess.run(["git", "rev-parse", "develop"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_excuse_does_not_return_after_a_pass(tmp_path):
    """ORCH-664 (1), the sequel: after a story's base paid the part (the
    record reads exit 0), a later story whose base fails again is refused —
    the excuse does not come back. The failing second base is built directly
    (the story world's second admit keeps the first base, so only the head
    failure is measured there): a take with the re-measure asked, at a commit
    whose lint exits 1, writes nothing and the record stays what it was, and
    the judge refuses a failure against the exit 0 the record holds."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "the flagger and the debt")
    set_keys(root, "commands", lint=f"{sys.executable} tools/flagger.py lint")
    _take_ingest(root, story_base_of(root))
    (root / "flag.json").write_text(json.dumps({"lint": 0}), encoding="utf-8")
    _commit_all(root, "the debt is paid")
    from tests.unit.test_baseline_green import admit_story

    first = admit_story(root, env)
    red_passes(root, first, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the first story, the part passing at its base")
    code, result, _err = green(root, first, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["lint"].exit == 0, stored.parts["lint"]
    # the second story's base fails again (the trunk's flag goes back to 1):
    # a failure is a failure now.
    second = admit_story(root, env)
    red_passes(root, second, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail"),
        case("tests.mod", "Suite::test_one_more")))
    gate_project.commit_story(root, {"flag.json": json.dumps({"lint": 1}),
                                     "tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_one_more")))},
                              "the second story, the part failing again")
    code, result, _err = green(root, second, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "commands.lint failed (exit 1)" in result["failures"], result["failures"]
    assert not any(one.startswith("lint failed at the baseline")
                   for one in result["metrics"]["notes"])
    # the failing second base, built directly: at a commit whose lint exits
    # 1, the green gate's prepare's take (the re-measure asked) writes
    # nothing — the record is byte for byte what it was — and the judge
    # refuses against the exit 0 the record holds.
    (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
    _commit_all(root, "a trunk commit whose lint fails again")
    failing_base = story_base_of(root)
    from tests.unit import baseline_project
    from vsdd.config import load

    ctx = baseline_project.job_context(root, commit=failing_base)
    before = _stored_parts_json(root)
    BL.take(ctx, "ingest", failing_base,
            config=load(root / ".factory" / "factory.toml"),
            outputs=[], remeasure_excused=True)
    assert _stored_parts_json(root) == before, (before,
                                                _stored_parts_json(root))
    verdict = BL.judge_findings(BL.read(root, "ingest").parts["lint"],
                                exit_code=1, now=None)
    assert verdict.failed is True, verdict


def test_remeasure_failure_leaves_record_as_it_stood(tmp_path):
    """ORCH-664 (1)'s other arm: a re-measure at the story's base that does
    not pass — the same status, another status, or a command that cannot
    start — writes nothing: the record is what it was, and the status first
    recorded stays the recorded one."""
    for base_flag, head_flag in ((1, 1), (2, 1), (127, 1)):
        sub = tmp_path / f"w{base_flag}"
        root, _run, env = make(sub, admit=False, base_suite=suite(
            case(FLAKE_CLASS, "test_mean_single_value")))
        tools = root / "tools"
        tools.mkdir(exist_ok=True)
        (tools / "flagger.py").write_text(LINT_FLAGGER, encoding="utf-8")
        (root / "flag.json").write_text(json.dumps({"lint": 1}), encoding="utf-8")
        _commit_all(root, "the flagger and the debt")
        ingest_head = story_base_of(root)
        set_keys(root, "commands", lint=f"{sys.executable} tools/flagger.py lint")
        _take_ingest(root, ingest_head)
        if base_flag != 1:
            (root / "flag.json").write_text(json.dumps({"lint": base_flag}),
                                            encoding="utf-8")
            _commit_all(root, "the trunk takes the flag on")
        from tests.unit.test_baseline_green import admit_story

        run = admit_story(root, env)
        red_passes(root, run, env, suite(
            case(FLAKE_CLASS, "test_mean_single_value"),
            case("tests.mod", "Suite::test_story_own", "fail")))
        before = _stored_parts_json(root)
        gate_project.commit_story(root, {"flag.json": json.dumps({"lint": head_flag}),
                                         "tally/blade.py": gate_project.BLADE_FIXED,
                                         "suite.json": json.dumps(suite(
                                             case(FLAKE_CLASS, "test_mean_single_value"),
                                             case("tests.mod", "Suite::test_story_own")))},
                                  "the story's own work")
        code, result, _err = green(root, run, env)
        assert result["passed"] is True, result["failures"]
        after = _stored_parts_json(root)
        assert after == before, (before, after)


def _stored_parts_json(root):
    """The record's baseline object as it stands on disk."""

    record = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    data = json.loads(record.read_text(encoding="utf-8"))
    return json.dumps(data.get("baseline", {}).get("parts"), sort_keys=True)


def _write_record_exit(root, name: str, exit_value: int, mode: str = None) -> None:
    """One part's recorded exit written by hand, the way a record taken
    before the cannot-start rule holds it (ORCH-812); with a ``mode``, the
    part's mode is written too, its identity list emptied."""

    record = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    data = json.loads(record.read_text(encoding="utf-8"))
    part = data["baseline"]["parts"][name]
    part["exit"] = exit_value
    if mode is not None:
        part["mode"] = mode
        part["ids"] = []
        part["count"] = 0
    record.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")


def _baseline_log_lines(log):
    """The counter's lines written from a detached `_tmp-baseline-` tree: the
    runs at a base."""
    if not log.is_file():
        return []
    return [one for one in log.read_text(encoding="utf-8").splitlines()
            if "_tmp-baseline-" in one]


def test_scan_base_runs_once_over_take_and_two_gates(tmp_path):
    """ORCH-664 (1), the confirm's count: the re-measure of an excused part
    is asked only for a part whose command the green gate runs, and scan is
    not one (the gate runs build, test, lint, format_check, ui_check and
    docs_check) — the excused scan command runs at the base once over a take
    and two green gates, the take's run, where the mark ran it once a gate."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    counter = tmp_path / "count_scan.py"
    counter.write_text(COUNTER, encoding="utf-8")
    log = tmp_path / "scan_runs.log"
    set_keys(root, "commands", scan=f"{sys.executable} {counter} {log}")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, first, _err = green(root, run, env)
    assert code == 0 and first["passed"] is True, first["failures"]
    gate_project.commit_story(root, {"suite.json": json.dumps(suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own"),
        case("tests.mod", "Suite::test_more")))}, "the head moves")
    code, second, _err = green(root, run, env)
    assert code == 0 and second["passed"] is True, second["failures"]
    assert len(_baseline_log_lines(log)) == 1, log.read_text(encoding="utf-8")


def test_not_excused_part_runs_at_the_base_once(tmp_path):
    """ORCH-664 (2), the ruled count 'none more than today' for a part that
    is not excused: a format part recorded 0 (its key unset) is measured at
    the take alone — one base run over a take and three green gates. Break:
    `_excused` widened to every part in mode `exit`."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    counter = tmp_path / "count_format.py"
    counter.write_text(COUNTER.replace("sys.exit(1)", "sys.exit(0)"),
                       encoding="utf-8")
    log = tmp_path / "format_runs.log"
    set_keys(root, "commands",
             format_check=f"{sys.executable} {counter} {log}")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    assert taken["parts"]["format"]["mode"] == "exit", taken["parts"]
    assert taken["parts"]["format"]["exit"] == 0, taken["parts"]
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    for name in ("Suite::test_more", "Suite::test_yet_one_more"):
        gate_project.commit_story(root, {"suite.json": json.dumps(suite(
            case(FLAKE_CLASS, "test_mean_single_value"),
            case("tests.mod", "Suite::test_story_own"),
            case("tests.mod", name)))}, "the head moves")
        code, result, _err = green(root, run, env)
        assert code == 0 and result["passed"] is True, result["failures"]
    assert len(_baseline_log_lines(log)) == 1, log.read_text(encoding="utf-8")


def test_second_take_job_runs_no_base_command(tmp_path):
    """ORCH-664 (2): no other take pays the re-measure's run — the take's
    keyword is default off, so a second take through the job (the ingest
    gate's caller) over a record whose lint stands excused runs the command
    at the base no more. Break: the take's keyword default on."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    counter = tmp_path / "count_lint.py"
    counter.write_text(COUNTER, encoding="utf-8")
    log = tmp_path / "lint_runs.log"
    set_keys(root, "commands", lint=f"{sys.executable} {counter} {log}")
    base = story_base_of(root)
    _take_ingest(root, base)
    before = len(_baseline_log_lines(log))
    assert before == 1, log.read_text(encoding="utf-8")
    taken = BL.take_job(root, "ingest", base, wait=180)
    assert taken.get("ok") is True, taken.get("error")
    assert len(_baseline_log_lines(log)) == before, log.read_text(encoding="utf-8")


def test_key_configured_later_names_the_new_finding(tmp_path):
    """ORCH-664 (2), G-key-configured-later as a unit: over a record whose
    lint stands excused (exit 1, no key), the report key configured later,
    the re-measure does not fire (`re_measured` asks for the key unset), the
    part rises to `ids` at the take of the key's commit, and the judge then
    names the new finding. Break: drop `not _report_relative` — the
    only-a-pass rule swallows the rise and no finding is ever named."""
    from tests.unit import baseline_project
    from tests.unit.test_baseline_green import admit_story
    from vsdd.config import load

    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    set_keys(root, "commands", lint=_exit_cmd(1))  # and no lint_report
    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    _take_ingest(root, base)
    stored = BL.read(root, "ingest")
    assert stored.parts["lint"].mode == "exit", stored.parts["lint"]
    assert stored.parts["lint"].exit == 1, stored.parts["lint"]
    # the trunk takes the key and a readable report on
    reports = root / "reports"
    reports.mkdir(exist_ok=True)
    (reports / "lint.sarif").write_text(TRACKED_SARIF, encoding="utf-8")
    set_keys(root, "commands", lint="true",
             lint_report="sarif:reports/lint.sarif")
    _commit_all(root, "the key arrives")
    later = story_base_of(root)
    ctx = baseline_project.job_context(root, commit=later)
    answer = BL.take(ctx, "ingest", later,
                     config=load(root / ".factory" / "factory.toml"),
                     outputs=[], remeasure_excused=True)
    assert answer["parts"]["lint"]["mode"] == "ids", answer["parts"]
    stored = BL.read(root, "ingest")
    assert stored.parts["lint"].mode == "ids", stored.parts["lint"]
    # a report holding the baseline's finding and a new one: the new one is
    # named, the baseline's own is not
    double = ("{\"runs\":[{\"tool\":{\"driver\":{\"name\":\"Lint\"}},"
              "\"results\":[{\"ruleId\":\"R1\"},{\"ruleId\":\"R2\"}]}]}")
    single = ("{\"runs\":[{\"tool\":{\"driver\":{\"name\":\"Lint\"}},"
              "\"results\":[{\"ruleId\":\"R2\"}]}]}")
    now = [one.identity for one in
           BL.read_sarif(_temp_sarif(tmp_path, "now.sarif", double), root)]
    wanted = [one.identity for one in
              BL.read_sarif(_temp_sarif(tmp_path, "wanted.sarif", single), root)]
    verdict = BL.judge_findings(stored.parts["lint"], exit_code=None, now=now)
    assert verdict.failed is False, verdict
    assert verdict.new == wanted, verdict


def _temp_sarif(tmp_path, name: str, body: str):
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return path


def _member_exit_commands(hub, xml_body: str, lint_body: str) -> None:
    """api's [repo.commands] view, shaped as test_hub_gates.py's own writer:
    the member's test pair, and a lint command that exits as told with no
    lint_report — the member's lint part stands excused once measured."""
    def toml(value: str) -> str:
        return value.replace("\\", "\\\\").replace("\"", "\\\"")

    body = "".join(
        f'{key} = "{toml(value)}"\n'
        for key, value in (
            ("test", f"echo '{xml_body}' > report.xml"),
            ("test_report", "junit:report.xml"),
            ("lint", lint_body),
        ))
    factory = hub / ".factory" / "factory.toml"
    text = factory.read_text()
    at = text.index('[[repo]]\nname = "web')
    head = text[:at]
    marker = "[repo.commands]\n"
    start = head.find(marker)
    if start != -1:
        head = head[:start]
    factory.write_text(head + marker + body + "\n" + text[at:], encoding="utf-8")


def _hub_home() -> str:
    import tempfile

    return tempfile.mkdtemp()


def test_hub_members_green_gate_remeasures(tmp_path):
    """ORCH-664 (2): the hub member's green gate re-measures its excused part
    at the story's base — the prepare's repo branch passes the keyword on
    (break: drop it there). Built from test_hub_gates.py's builders: the
    member api's record ingest.api holds lint excused at exit 1, the member's
    lint exits 0 from the trunk on, and the story's green gate writes the
    pass into the member's record."""
    from tests.unit.hub_project import SESSION, caller, make_hub, vsdd
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state import runs as runs_mod
    from vsdd.state.cycles import cycle_read, cycle_write

    failing = ("<testsuite><testcase name=\"the-one\" classname=\"c\">"
               "<failure message=\"x\"/></testcase></testsuite>")
    hub = make_hub(tmp_path)
    _hub_set(hub, "branches.integration", "main")
    _hub_set(hub, "commands.test",
             f"echo '{failing}' > report.xml")
    _hub_set(hub, "commands.test_report", "junit:report.xml")
    _member_exit_commands(hub, failing, "exit 1")
    site = SH.site(hub, "")
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="api", stories=[],
    )["run"]["id"]
    baseline = gate_ingest.measure(hub, "", ingest_run, repo="api", wait=180)
    assert baseline.get("state") != "pending", baseline
    record = BL.read(hub, "ingest", repo="api")
    assert record is not None, baseline
    assert record.parts["lint"].mode == "exit", record.parts["lint"]
    assert record.parts["lint"].exit == 1, record.parts["lint"]
    runs_mod.run_end(hub, ingest_run)
    # the member's debt is paid: its lint exits 0 from now on
    _member_exit_commands(hub, failing, "exit 0")
    from tests.unit.hub_project import admitted_story

    run = admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    # the red gate needs a new failing test of the story's own (as
    # test_story's red_xml): the member's suite now fails one more case
    red_xml = ("<testsuite><testcase name=\"the-one\" classname=\"c\">"
               "<failure message=\"x\"/></testcase><testcase name=\"new-one\" "
               "classname=\"c\"><failure message=\"y\"/></testcase></testsuite>")
    _member_exit_commands(hub, red_xml, "exit 0")
    cycle_record = cycle_read(hub, "c-1")
    cycle_record["baseline"] = "ingest"
    cycle_write(hub, cycle_record)
    code, out, err = vsdd(hub, "gate", "red", "--story", "S-1.01",
                          "--run", run, "--json", key=caller(hub),
                          tmp=_hub_home())
    assert code == 0, (out, err)
    green_xml = ("<testsuite><testcase name=\"the-one\" classname=\"c\">"
                 "<failure message=\"x\"/></testcase>"
                 "<testcase name=\"new-one\" classname=\"c\"/></testsuite>")
    _member_exit_commands(hub, green_xml, "exit 0")
    code, out, err = vsdd(hub, "gate", "green", "--story", "S-1.01",
                          "--run", run, "--json", key=caller(hub),
                          tmp=_hub_home())
    assert code == 0, (out, err)
    green_answer = json.loads(out)
    assert green_answer["passed"] is True, green_answer["failures"]
    member_after = BL.read(hub, "ingest", repo="api")
    assert member_after.parts["lint"].exit == 0, member_after.parts["lint"]


def _hub_set(hub, key: str, value: str) -> None:
    from tests.unit.hub_project import vsdd

    code, out, err = vsdd(hub, "config", "set", key, value, tmp=_hub_home())
    assert code == 0, (out, err)


def test_f_the_pages_say_the_rule(tmp_path):
    """(f): each page says the fact, in the sentence that states it. The
    pages are read flattened, so a markdown line wrap cannot hide a fact."""
    records = " ".join(
        design_path("records/baseline.md").read_text(encoding="utf-8").split())
    assert "measured in mode `exit`" in records
    assert "report key is not" in records
    # C1-3: the specification sentence has no "today"; the fact is the rule
    # of a part in `none`.
    assert ("a non-zero exit of the command fails the gate, as for any part "
            "in `none`") in records
    # C1-2 part 2: the head rule of a command that cannot start.
    assert ("cannot start at the story's head (exit 126 or 127) is no "
            "inherited failure") in records
    gate_green = " ".join(
        design_path("commands/gate-green.md").read_text(encoding="utf-8").split())
    assert "with its report key configured or not" in gate_green
    assert "keeps its failure line whatever the verdict" in gate_green
    # ORCH-662, way (A), its cost, and ORCH-664's excuse-end, in the pages.
    assert "another non-zero status is a failure of another kind" in records
    assert "The excuse ends when the command first passes at a story's base" in records
    # the re-measure's write rule has its one home in the record page's own
    # passage (the Judgement states the excuse-end, not this)
    assert "of such a re-measure only a pass is written" in records
    assert "a tool whose exit status counts or encodes its findings fails a" in records
    assert "another status is not excused" in gate_green
    # ORCH-811's closing rule of the third round, widened to the shell's
    # shape by ORCH-1803: a negative value is never a status, and neither is
    # the shell's 128 above a signal's number, at the take and in the judge;
    # the green gate's refusal line says so in place of the second status.
    assert ("A negative value is never a status, and the shell's own 128 above a signal's number is no status "
            "but a signal's: the take leaves a finding command killed by a signal at the base unmeasured, "
            "records the suite a signal killed there as `exit` with the death's status — the negative value "
            "where the lane's shell `exec`'d the program, the shell's 129 up to 128 + the system's highest "
            "signal's number, read at the judging, where it did not — and a record that holds a death by "
            "signal in either shape excuses nothing at any gate, handed a status or not") in records
    assert ("For a death by signal, or a command that did not run (exit -1), the line says so in "
            "place of the second status") in gate_green
    # the fourth round: the tests part's refusal line says what happened
    # (Y7), and the wave gate's suite hands its status (Y3).
    assert ("the green gate and the wave gate's suite hand the status the command exited with "
            "now") in records
    assert "A tests part in mode `exit` refuses with a line that says what happened" in gate_green
    assert "commands.test exited 0 and its report names failing cases" in gate_green
    # the fifth round (Z2), (Z3) way (c) and (Z7): the tests part's remedy
    # is what a story's green gate needs to measure the part again, the wave
    # gate measures no part again — a named limit of 1.0 — and the
    # cannot-start rule is said of the finding commands, with the suite's
    # own recording beside it.
    assert ("this gate measures the part again once it has kept a readable report "
            "of the suite at the story's base, at the path `commands.test_report` "
            "names — the run that first keeps the report measures the part at the "
            "next run") in records
    assert ("the wave gate measures no part again, and a story's green gate measures "
            "the part once it has kept a readable report of the suite at that story's "
            "base — the run that first keeps the report measures the part at the "
            "next run") in records
    assert ("A command of `lint`, `format` or `scan` that cannot start at the base") in records
    assert ("a suite that cannot start there is recorded in mode `exit` with its "
            "status, which the judge refuses") in records
    assert ("it measures the part again once it has kept a readable report of the "
            "suite at the story's base") in gate_green
    brownfield = design_path("topics/brownfield.md").read_text(encoding="utf-8")
    assert "is such a part, measured by its exit status alone" in brownfield
    assert "excused no more once the command first passes at a story's base" in brownfield


def test_judge_recorded_negative_alone_refuses():
    """ORCH-811, the fourth round (Y1): a record that holds a negative value
    excuses nothing at any gate, handed a status or not. The judge's
    recorded-alone arm — a caller that hands no status — refuses a recorded
    -1 with the did-not-run sentence said of the baseline, another negative
    value with the signal named, every failing case new, the tests' remedy
    in both. Red on the r3 mark: the arm excused a recorded negative."""
    def part_with(exit_code):
        return BL.Part(name="tests", mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    minus_one = BL.judge_tests(part_with(-1), ["case-a", "case-b"], own=["case-a"])
    assert minus_one.new == ["case-a", "case-b"], minus_one
    assert ("did not run at the baseline, or was killed by signal 1"
            in minus_one.note), minus_one
    assert WAVE_TEST_REMEDY in minus_one.note, minus_one
    assert "cannot fail this gate" not in minus_one.note, minus_one
    killed = BL.judge_tests(part_with(-9), ["case-a", "case-b"], own=["case-a"])
    assert killed.new == ["case-a", "case-b"], killed
    assert "killed by signal 9 at the baseline" in killed.note, killed
    assert WAVE_TEST_REMEDY in killed.note, killed
    assert "cannot fail this gate" not in killed.note, killed


@pytest.mark.parametrize("recorded,said", [
    (-1, "did not run at the baseline, or was killed by signal 1"),
    (-9, "killed by signal 9 at the baseline"),
])
def test_wave_record_holding_negative_tests_refuses(tmp_path, recorded, said):
    """ORCH-811, the fourth round (Y1) through the wave gate: a record whose
    tests part is written as {mode exit, -1} or {mode exit, -9} — a record
    taken before the take's rule — excuses nothing; the wave refuses with
    `the suite fails on what the baseline does not list` and the suite
    check's note names the command that did not run, or the signal."""
    from tests.cross.test_baseline__gate_wave import _work
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    _write_record_exit(ns.root, "tests", recorded, mode="exit")
    wave_project.deliver(ns, STORY, {"tally/test_extra.py": "def test_the_extra_case_fails():\n"
                                    "    assert False, 'the failure of the head'\n"},
                         message="the head's extra failing test")
    output = _work(ns, baseline_head)
    checks = (output.get("metrics") or {}).get("checks") or {}
    suite_check = checks.get("suite") or {}
    assert output.get("passed") is False, output.get("failures")
    assert any("the suite fails on what the baseline does not list" in str(one)
               for one in output.get("failures") or []), output.get("failures")
    assert suite_check.get("baseline") == "applied", suite_check
    assert said in str(suite_check.get("baseline_note")), suite_check
    assert "cannot fail this gate" not in str(suite_check.get("baseline_note")), suite_check


@pytest.mark.parametrize("signal_number,head_exit", [
    (-9, 1),
    (-9, 2),
    (-15, 1),
    (-15, 2),
])
def test_suite_killed_at_the_base_is_recorded(tmp_path, signal_number, head_exit):
    """fix-baseline-exit-r3-C2-1 (Y2): a death at the base never leaves the
    tests row `none`. A suite killed by SIGKILL (9) and by SIGTERM (15)
    behind `exec` at the base is recorded {mode exit, exit N} with the
    negative value; a stranger failing at the head with exit 1 and with
    exit 2 refuses, the refusal's line names the death at the baseline, and
    the record still holds the negative value after the gate. Red on the r3
    mark: the take wrote the tests row `none`. The test command is a script
    that dies only in a take's detached tree (`_tmp-baseline-` in its path)
    and runs the sample's suite elsewhere, so the red gate passes."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    die = ("import os, signal, sys\n"
           "if \"_tmp-baseline-\" in os.getcwd():\n"
           f"    signal_number = {abs(signal_number)}\n"
           "    if signal_number == 15:\n"
           "        signal.signal(signal.SIGTERM, signal.SIG_DFL)\n"
           "    os.kill(os.getpid(), signal_number)\n"
           "os.execv(sys.executable, [sys.executable, \"tools/fake_suite.py\"])\n")
    (tools / "die.py").write_text(die, encoding="utf-8")
    _commit_all(root, "the killer")
    from tests.unit._repo import set_keys as sk
    from tests.unit.test_baseline_green import admit_story

    sk(root, "commands", test=f"exec {sys.executable} tools/die.py")
    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == signal_number, \
        tests_part
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=head_exit))},
                              "the head: a stranger fails")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert any(f"commands.test failed (exit {head_exit}): tests was killed by "
               f"signal {abs(signal_number)} at the baseline" in one
               for one in result["failures"]), result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "exit" \
        and stored.parts["tests"].exit == signal_number, stored.parts["tests"]


def test_lint_killed_at_the_base_with_report_configured_not_measured(tmp_path):
    """fix-baseline-exit-r3-C2-1 (Y2), the finding rows' own rule kept: a
    lint whose report key is configured and that is killed by SIGKILL behind
    `exec` at the base is left `none` with the signal's reason, as today."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "die.py").write_text(SIGKILL_DEATH, encoding="utf-8")
    _commit_all(root, "the killer")
    from tests.unit._repo import set_keys as sk
    from tests.unit.test_baseline_green import admit_story

    sk(root, "commands", lint=f"exec {sys.executable} tools/die.py",
       lint_report="sarif:build/lint.sarif")
    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    lint = taken["parts"]["lint"]
    assert lint["mode"] == "none", lint
    assert "was killed by signal 9 at the base: not measured" in lint["reason"], lint


@pytest.mark.parametrize("head_exit,ruled", [(2, "refuses"), (1, "excused")])
def test_wave_suite_hands_its_status(tmp_path, head_exit, ruled):
    """fix-baseline-exit-r3-C1-2, the ruling (Y3): the wave gate's suite
    hands its present status to the judge at both calls, so the tests part
    in mode `exit` is excused for the recorded status alone. A record
    written as exit 1 excuses a head suite that exits 1; a head suite that
    exits 2 on a case of no one's refuses, and the suite check's note names
    both statuses and the tests' remedy. Red on the r3 mark: the wave's
    call handed no status, so every present status was excused."""
    from tests.cross.test_baseline__gate_wave import _work
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    _write_record_exit(ns.root, "tests", 1, mode="exit")
    if head_exit != 1:
        wave_project.set_keys(ns.root, "commands",
                              test=f"{sys.executable} tools/junit_runner.py || exit 2")
    wave_project.deliver(ns, STORY, {"tally/test_extra.py": "def test_the_extra_case_fails():\n"
                                    "    assert False, 'the failure of the head'\n"},
                         message="the head's extra failing test")
    output = _work(ns, baseline_head)
    checks = (output.get("metrics") or {}).get("checks") or {}
    suite_check = checks.get("suite") or {}
    if ruled == "excused":
        assert output.get("passed") is True, output.get("failures")
        assert suite_check.get("baseline") == "applied", suite_check
        assert "while it exits 1 as it did at the baseline" \
            in str(suite_check.get("baseline_note")), suite_check
        return
    assert output.get("passed") is False, output.get("failures")
    assert any("the suite fails on what the baseline does not list" in str(one)
               for one in output.get("failures") or []), output.get("failures")
    assert suite_check.get("baseline") == "applied", suite_check
    assert "tests exited 1 at the baseline and 2 at this gate, and another " \
        "status is not excused; " + WAVE_TEST_REMEDY \
        in str(suite_check.get("baseline_note")), suite_check


def test_green_tests_excuse_ends_through_the_real_take(tmp_path):
    """ORCH-683's open part (Y5): the excuse ends when the part first
    passes. The tests part is taken {exit 1} by an exit-1 test command at
    the take (as test_baseline_green.py::test_exit_mode_note does), the
    story's base suite passing and the red gate's kept base report left
    standing, a stranger failing at the head with exit 1: the green gate's
    prepare rises the part to `ids` and the gate refuses with the stranger's
    failed line, and the record's tests part reads `ids` after the gate.
    Red on the r4 mark: no test held the rule, and breaking
    `_risable_today`'s kept-report answer turned no test."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    from tests.unit._repo import set_keys as sk
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    sk(root, "commands", test=f"{sys.executable} -c 'import sys; sys.exit(1)'")
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == 1, tests_part
    sk(root, "commands", test=f"{sys.executable} tools/fake_suite.py")
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail")))},
                              "the head: a stranger fails")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert not any("cannot fail this gate" in one
                   for one in result["metrics"]["notes"]), result["metrics"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "ids", stored.parts["tests"]


@pytest.mark.parametrize("recorded,head_exit,ruled", [
    (1, 0, "exited-zero"),
    (1, 127, "cannot-start"),
    (127, 127, "recorded-cannot-start"),
    (-9, -9, "recorded-negative-killed-at-this-gate"),
    (-1, -1, "recorded-did-not-run-killed-by-1-at-this-gate"),
])
def test_refusal_line_tests_says_what_happened(tmp_path, recorded, head_exit, ruled):
    """fix-baseline-exit-r3-C2-3 (Y7) and the fifth round's (Z5): the tests
    part's refusal line at the green gate says what happened, and a record
    that holds a negative value keeps the line whatever the head answers —
    the head killed by the same signal after its report included. A suite
    that exits 0 while its report names a failing case is not said to have
    failed; a cannot-start code keeps the command's line with the
    cannot-start sentence. Red on the r3 mark: the exit-0 line read
    `commands.test failed (exit 0)`, and the cannot-start sentence stood in
    `metrics.notes` alone. The recorded cannot-start world (the confirm's
    part: the test command exits 127 at the take, the head's command writes
    its report naming a stranger failing and exits 127) holds the line too,
    whoever the record matched — red on the r4 mark, where the line was
    gated on the record's inequality. The negative world (the fifth round's
    (Z5): the record -9 by a suite killed behind `exec` at the take, the
    head's suite writes its report and is then killed by SIGKILL) holds the
    exact line — red on the r4 mark, where the failures held the stranger's
    line alone and the death sentence stood in `metrics.notes` alone. The
    did-not-run world (fix-baseline-exit-r5-C2-1: the record -1 by a suite
    killed by SIGHUP behind `exec` at the take, the head's suite killed by
    SIGHUP after its report) is held by the same clause — its boundary break,
    the clause read `< -1`, turned no test before the case stood."""
    root, _run, env = make(tmp_path, admit=False, base_suite={"cases": "not a list"})
    from tests.unit.test_baseline_green import admit_story

    if recorded in (-9, -1):
        # the suite that dies behind `exec`: at a detached base tree it dies
        # before any report; at a story's worktree it writes its report
        # first, and is then killed — by SIGKILL in the -9 world, by SIGHUP
        # (the file's SIGHUP_DEATH death) in the -1 world. Committed before
        # the base is fixed, so the take's tree holds it.
        tools = root / "tools"
        tools.mkdir(exist_ok=True)
        body = ("import os, signal, subprocess, sys\n"
                "if \"_tmp-baseline-\" not in os.getcwd():\n"
                "    subprocess.call([sys.executable, \"tools/fake_suite.py\"])\n")
        if recorded == -1:
            body += "signal.signal(signal.SIGHUP, signal.SIG_DFL)\n"
        death = "signal.SIGKILL" if recorded == -9 else "signal.SIGHUP"
        body += f"os.kill(os.getpid(), {death})\n"
        (tools / "die_suite.py").write_text(body, encoding="utf-8")
        _commit_all(root, "the suite that dies behind exec")
    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    if recorded == 127:
        # the test command exits 127 at the take: no report is written, and
        # the part records the status (D2's rule for the tests row)
        set_keys(root, "commands",
                 test=f"{sys.executable} -c 'import sys; sys.exit(127)'")
    if recorded in (-9, -1):
        # the suite is killed by a signal behind `exec` at the take: the part
        # records the negative value (the fourth round's (Y2))
        set_keys(root, "commands",
                 test=f"exec {sys.executable} tools/die_suite.py")
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == recorded, tests_part
    if recorded not in (-9, -1):
        set_keys(root, "commands", test=f"{sys.executable} tools/fake_suite.py")
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=head_exit))},
                              "the head: a stranger fails")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    if ruled == "exited-zero":
        assert ("commands.test exited 0 and its report names failing cases: "
                "tests exited 1 at the baseline and 0 at this gate, and another "
                "status is not excused; " + GREEN_TEST_REMEDY) \
            in result["failures"], result["failures"]
        assert not any("commands.test failed (exit 0)" in one
                       for one in result["failures"]), result["failures"]
    elif ruled == "recorded-negative-killed-at-this-gate":
        assert ("commands.test failed (exit -9): tests was killed by signal 9 "
                "at the baseline, and that is not excused; " + GREEN_TEST_REMEDY) \
            in result["failures"], result["failures"]
    elif ruled == "recorded-did-not-run-killed-by-1-at-this-gate":
        assert ("commands.test failed (exit -1): tests did not run at the "
                "baseline, or was killed by signal 1: a tool that did not "
                "run is not excused; " + GREEN_TEST_REMEDY) \
            in result["failures"], result["failures"]
    else:
        assert ("commands.test failed (exit 127): tests cannot start at this gate "
                "(exit 127): a tool that did not run is not excused") \
            in result["failures"], result["failures"]


def test_remedy_of_a_record_holding_a_negative_value(tmp_path):
    """The fifth round's ruling ((Z3) way (c), the limit of 1.0) on the
    fourth round's rider (5): at the wave gate's suite, where no command
    measures a tests part in mode ``exit`` again once the specification is
    approved, the note names no step — it says that the wave gate measures
    no part again and that a story's green gate does, once the suite writes
    a readable report at that story's base. A record whose tests part holds
    {exit -9} — written by hand, a record taken before the take's rule —
    makes the wave gate refuse with the death at the baseline named and the
    wave's sentence; the repaired test command and a second wave leave the
    note, the verdict and the record as they were: the limit, pinned. No
    word of the ingest's gate stands in any of it."""
    from tests.cross.test_baseline__gate_wave import _work
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY

    ns, baseline_head = _wave_project_with_baseline(tmp_path)
    _write_record_exit(ns.root, "tests", -9, mode="exit")
    wave_project.deliver(
        ns, STORY, {"tally/test_extra.py": "def test_the_extra_case_fails():\n"
                    "    assert False, 'the failure of the head'\n"},
        message="the head's extra failing test")
    output = _work(ns, baseline_head)
    assert output.get("passed") is False, output.get("failures")
    checks = (output.get("metrics") or {}).get("checks") or {}
    suite_check = checks.get("suite") or {}
    assert suite_check.get("baseline") == "applied", suite_check
    note = str(suite_check.get("baseline_note"))
    assert "killed by signal 9 at the baseline" in note, note
    assert WAVE_TEST_REMEDY in note, note
    assert "ingest" not in note, note
    failures_first = list(output.get("failures") or [])
    # the repaired test command — the command already writes its report at
    # the head, and the person's repair is the command held as it is, the
    # key set to the value it has — and a second wave: the wave gate
    # measures no part again, so the note, the verdict and the record stand.
    wave_project.set_keys(ns.root, "commands",
                          test=f"{sys.executable} tools/junit_runner.py")
    output = _work(ns, baseline_head)
    assert output.get("passed") is False, output.get("failures")
    assert "the suite fails on what the baseline does not list: 1 new" \
        in (output.get("failures") or []), output.get("failures")
    assert (output.get("failures") or []) == failures_first, \
        (failures_first, output.get("failures"))
    checks = (output.get("metrics") or {}).get("checks") or {}
    suite_check = checks.get("suite") or {}
    assert suite_check.get("baseline") == "applied", suite_check
    note = str(suite_check.get("baseline_note"))
    assert "killed by signal 9 at the baseline" in note, note
    assert WAVE_TEST_REMEDY in note, note
    stored = BL.read(ns.root, "ingest")
    assert stored.parts["tests"].mode == "exit" \
        and stored.parts["tests"].exit == -9, stored.parts["tests"]


def test_remedy_of_a_negative_record_at_the_green_gate(tmp_path):
    """The rider (5)'s green-gate twin for the (Y2) record, the fifth round's
    ruling (Z2): a suite killed by SIGKILL behind `exec` at the base is
    recorded {exit -9}, the green gate refuses with the death at the baseline
    and the remedy that names what this gate needs — the part measured again
    once a readable report of the suite is kept at the story's base, at the
    path `commands.test_report` names. The remedy carried out as the line
    says it and nothing else — the test command made to write its report —
    leaves a record the same gate measures again at the story's base and
    judges by name: the stranger's failed line, no death note. No ingest's
    gate, no decision reopened, no reset: the world is the approved one."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    die = ("import os, signal, sys\n"
           "if \"_tmp-baseline-\" in os.getcwd():\n"
           "    os.kill(os.getpid(), 9)\n"
           "os.execv(sys.executable, [sys.executable, \"tools/fake_suite.py\"])\n")
    (tools / "die.py").write_text(die, encoding="utf-8")
    _commit_all(root, "the killer")
    from tests.unit._repo import set_keys as sk
    from tests.unit.test_baseline_green import admit_story

    sk(root, "commands", test=f"exec {sys.executable} tools/die.py")
    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == -9, tests_part
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=1))},
                              "the head: a stranger fails")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert any(("commands.test failed (exit 1): tests was killed by signal 9 "
                "at the baseline, and that is not excused; " + GREEN_TEST_REMEDY)
               in one for one in result["failures"]), result["failures"]
    assert not any("ingest" in one
                   for one in result["metrics"]["notes"]), result["metrics"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "exit" \
        and stored.parts["tests"].exit == -9, stored.parts["tests"]
    # the remedy, as the line says it and nothing else: the test command is
    # made to write its report at the base (the dying exec replaced), and the
    # next green gate's prepare measures the part again at the story's base.
    sk(root, "commands", test=f"{sys.executable} tools/fake_suite.py")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert not any("killed by signal 9" in one
                   for one in result["failures"]), result["failures"]
    assert not any("killed by signal 9" in one
                   for one in (result["metrics"] or {}).get("notes") or []), result["metrics"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "ids", stored.parts["tests"]


def test_remedy_of_an_exit_record_at_the_green_gate(tmp_path):
    """The fifth round's (Z8) twin (ii) for a record {exit 1} whose take
    wrote no report by its command's own doing (a plain exit-1 test command
    at the take, the base's own data sound): the step the green gate's
    remedy names — the test command made to write its report — and nothing
    else has the same gate measure the part again at the story's base, the
    part reads `ids`, and the head's failing case is judged by its name,
    with no status line and no death note. (The record's refusal line in an
    exit world is pinned by the worlds whose base keeps no readable report:
    test_green_tests_exit_status_rules[2-refuses] and
    test_green_remeasure_needs_a_readable_base_report.)"""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    from tests.unit._repo import set_keys as sk
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    sk(root, "commands", test=EXIT1)
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == 1, tests_part
    # the remedy's step, carried out and nothing else: the test command is
    # made to write its report (the plain exit-1 replaced).
    sk(root, "commands", test=f"{sys.executable} tools/fake_suite.py")
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=2))},
                              "the head: a stranger fails, another status")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert not any("another status" in one for one in result["failures"]), \
        result["failures"]
    assert not any("killed" in one
                   for one in (result["metrics"] or {}).get("notes") or []), \
        result["metrics"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "ids", stored.parts["tests"]
    assert stored.parts["tests"].at[:12] == base[:12], stored.parts["tests"]


def test_green_remeasure_needs_a_readable_base_report(tmp_path):
    """The fifth round's (Z2), its condition and not a promise: at the world
    of the base's own broken data (the suite's report unreadable at the
    base, the fixture of test_green_tests_exit_status_rules) the refusal's
    line is written and sends nobody to a command — no step the line names
    makes the base's suite write a readable report — and a second green
    gate, nothing repaired, answers the same refusal with the same line, the
    record holding the recorded status still."""
    root, _run, env = make(tmp_path, admit=False, base_suite={"cases": "not a list"})
    from tests.unit.test_baseline_green import admit_story

    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == 1, tests_part
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=2))},
                              "the head: a stranger fails, another status")
    line = ("commands.test failed (exit 2): tests exited 1 at the baseline and 2 "
            "at this gate, and another status is not excused; " + GREEN_TEST_REMEDY)
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert line in result["failures"], result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "exit" \
        and stored.parts["tests"].exit == 1, stored.parts["tests"]
    # no step is promised: the base's own data is broken, the line says what
    # the gate needs and sends nobody to a command, and the second gate —
    # nothing repaired — answers the same refusal.
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert line in result["failures"], result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "exit" \
        and stored.parts["tests"].exit == 1, stored.parts["tests"]


def test_remedy_times_the_rise_by_the_kept_report(tmp_path):
    """fix-baseline-exit-r5-C1-1, the timing stated as built: the green
    gate's prepare measures a tests part in mode ``exit`` again only when a
    readable base report is already kept (the kept report is written by the
    gate's own base run inside the comparison, or by the red gate), so where
    the take left no readable report the first green gate after the step
    gives the same refusal once more, and the next one measures the part.
    The suite dies in EVERY tree whose path holds ``_tmp-base`` — the take's
    detached tree and the base report's tree — set before the story is
    admitted: the take records {exit -9} and no base report is kept. Gate 1
    refuses with the death and the remedy; the step, and nothing else, makes
    the test command write its report; gate 2 answers the same refusal with
    the same line, the record holding {exit -9} still, and its own base run
    is the run that first keeps the report; gate 3, nothing more done, reads
    `ids` and refuses the stranger by name, with no death line."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value")))
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    die = ("import os, signal, sys\n"
           "if \"_tmp-base\" in os.getcwd():\n"
           "    os.kill(os.getpid(), 9)\n"
           "os.execv(sys.executable, [sys.executable, \"tools/fake_suite.py\"])\n")
    (tools / "die.py").write_text(die, encoding="utf-8")
    _commit_all(root, "the killer, in every base tree")
    from tests.unit._repo import set_keys as sk
    from tests.unit.test_baseline_green import admit_story

    sk(root, "commands", test=f"exec {sys.executable} tools/die.py")
    run = admit_story(root, env)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    taken = _take_ingest(root, base)
    tests_part = taken["parts"]["tests"]
    assert tests_part["mode"] == "exit" and tests_part["exit"] == -9, tests_part
    assert BL._kept_report_parses(root, base) is False, taken
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         exit=1))},
                              "the head: a stranger fails")
    line = ("commands.test failed (exit 1): tests was killed by signal 9 "
            "at the baseline, and that is not excused; " + GREEN_TEST_REMEDY)
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert line in result["failures"], result["failures"]
    # the remedy, as the line says it and nothing else: the test command is
    # made to write its report (the dying exec replaced).
    sk(root, "commands", test=f"{sys.executable} tools/fake_suite.py")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert line in result["failures"], result["failures"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "exit" \
        and stored.parts["tests"].exit == -9, stored.parts["tests"]
    assert BL._kept_report_parses(root, base) is True, stored
    # the run that first keeps the report is over: the next gate measures
    # the part again at the story's base and judges the stranger by name.
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "failed: tests.mod::Suite::test_stranger" in result["failures"], \
        result["failures"]
    assert not any("killed by signal 9" in one
                   for one in result["failures"]), result["failures"]
    assert not any("killed by signal 9" in one
                   for one in (result["metrics"] or {}).get("notes") or []), \
        result["metrics"]
    stored = BL.read(root, "ingest")
    assert stored.parts["tests"].mode == "ids", stored.parts["tests"]


def _commit_all(root, message: str) -> None:
    import subprocess

    subprocess.run(["git", "add", "-A"], cwd=root, check=True,
                   capture_output=True, text=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True,
                   capture_output=True, text=True)


def test_flag_judge_hands_the_on_run_status(tmp_path):
    """fix-baseline-exit-r3-C1-3: the flag judge is handed the on-run's
    status — a flag story whose baseline's tests part is recorded
    ``{mode exit, exit 1}``: an on-run that fails a case of no one's and
    exits 2 refuses the story, the same status excused. Red on the base:
    ``_flag_suite`` answered the code and the caller dropped it, so the part
    was excused whatever the on-suite exited with."""
    import subprocess
    from pathlib import Path

    from tests.unit import flags_story_project as world
    from vsdd.flags import story_checks as SCK
    from vsdd.gates.gatelib import _flag_judge_of
    from vsdd.gates.junit import Case

    def head_of(tree):
        done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tree,
                              capture_output=True, text=True)
        return done.stdout.strip()

    def world_load(root):
        from vsdd.config import load

        return load(Path(root) / ".factory" / "factory.toml")

    def flag_gate(root, suite):
        tree = world.worktree_of(root)
        spec = {
            "story": world.STORY,
            "head": head_of(tree),
            "base": head_of(tree),
            "cycle": "c-1",
            "worktree": tree,
            "config": world_load(root),
        }
        gate = SCK.Gate.open(
            root, spec, since="", suite=suite, command=None,
            base_cases=lambda: {}, base_tree=None,
        )
        gate.set_baseline(_recorded_tests_part(1))
        gate.judge = _flag_judge_of(gate)
        return gate

    def _recorded_tests_part(exit_code):
        return SimpleNamespace(parts={"tests": BL.Part(
            name="tests", mode="exit", at="a", exit=exit_code, count=0,
            ids=(), sample=[], reason="")})

    def suite_with(code):
        def suite(override):
            stranger = Case(identity="tests.test_other.TestOther.test_stranger",
                            classname="t", name="test_stranger", failed=True)
            return {"tests.test_other.TestOther.test_stranger": stranger}, code
        return suite

    root, _run = world.make_project(tmp_path)
    refused = flag_gate(root, suite_with(2)).suite()
    assert any(one.startswith("F-ON: tests.test_other.TestOther.test_stranger "
                              "fails with checkout_v2 on")
               for one in refused), refused
    assert any("tests exited 1 at the baseline and 2 at this gate, and another "
               "status is not excused" in one for one in refused), refused
    passed = flag_gate(root, suite_with(1)).suite()
    assert not any(one.startswith("F-ON: tests.test_other.")
                   for one in passed), passed
