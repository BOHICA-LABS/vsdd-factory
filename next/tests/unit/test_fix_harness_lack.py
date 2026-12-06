"""ORCH-684 (1): while the readiness lack ``scaffold`` stands, the lack
``harness`` asks only for what the scaffold chore cannot give.

On an empty repository the plan gate asked two readiness chores, the
scaffold and the test harness; the scaffold chore's own green gate runs the
configured test command and so writes the first test, so where the
toolchain names a test command and its report alone the harness chore had
nothing left to change, its delivery was refused, and the wave ran again.
The ruling (the orchestrating session's, 2026-12-05): while the scaffold is
lacking, the harness is lacking only for no test command, no ``junit:``
report path, a measured suite of ``no_report`` (a command that ran and
wrote no report), or a configured ``commands.build``, ``commands.lint`` or
``commands.format_check``; no ``tests`` file and a measured suite of
``none`` are the scaffold's to cure. While the scaffold is not lacking the
harness clause is the base's. A gate never lands wider than its ruling: the
clause only lifts the base's harness lack and never adds one, so a
configured build, lint or format-check command KEEPS the lack the base's
clause finds (no ``tests`` file, or a suite of ``none`` or ``no_report``)
and asks none where the base asks none (fix-harness-lack-C1-1: the first
round's clause asked the harness for such a command alone, on a repository
with a tests file where the base asked the scaffold alone).

The worlds are the ruling's twelve (W1 to W12, and W2b beside W2: a report
path that is no ``junit:`` path; W10b beside W10: a tracked tests file and a
build, lint or format-check command), each on a repository of the landed
builders (``test_fix_scaffold_lack._repo``, ``._to_the_plan``, ``._chore``;
``_repo.set_keys``), each measured at every suite the plan gate can be
handed. W1's kind is the one kind the change answers with fewer chores than
the base: the scaffold lacking, a test command and a report path set, no
build, lint or format-check command, and the suite not ``no_report``.
Every other cell is the base's, value for value, and a grid of the
configurations beside the worlds holds that bound cell by cell: no cell
asks more chores than the base, and fewer only in W1's kind.

Measured on the base a7f1ae20 (2026-12-05) before the change, through the
queue: 13 of 70 cases red, all of W1's kind (W1 at the suites "", none,
passing and failing; W9 before its chore at the same four; W10 at the suite
none; W1 through the gate: metrics.lacks ['scaffold', 'harness'] and two
P-READY findings; with the one scaffold chore the gate failing 'the project
lacks harness: add a chore story in E-0 with impl_method: toolchain'; W11's
empty member reading 'web: harness'; W12's readiness listing the harness
need); the other 57 green.

Measured again in the second round (2026-12-05), through the queue, with
W10b, its gate cases and the grid added (92 cases): on the base a7f1ae20, 15
red, the 13 above and the grid's two file sets whose scaffold is lacking
(``notes``: 4 cells, W1 at the suites unmeasured, none, passing and failing;
``notes+tests``: 1 cell, W10 at none), every cell of W1's kind, and W10b's
18 cases green; on the first round's mark 35e0413f, 13 red, all of W10b's
kind (W10b at the suites unmeasured, passing and failing, 9 cases; the
grid's ``notes+tests``, 9 cells; W10b's 3 gate cases, failing with
'P-READY:no_chore:lack: harness'); after the change all 92 pass.

The closing round (ORCH-742 by way (A) and ORCH-743, the orchestrating
session's ruling of 2026-12-05): the first round's lift stands only where a
scaffold chore can still run for the root the function is handed — not at a
hub's member, not where a chore of the scaffold's method stands done in any
cycle or descoped — and the test command is read stripped where the lift
reads it. In the three worlds and at a hub's empty member the plan gate
answers as the base and asks the harness chore again; W11 is brought to the
base's answer (the empty member reads ``web: scaffold`` AND ``web:
harness``). A test command of blanks alone is no test command for the lift,
while past the scaffold the base's clause keeps the value it reads: a blank
command there answers as the base does."""

from __future__ import annotations

import json

import pytest

from tests.unit import gate_plan_project as gp
from tests.unit import survey_plan_project as spp
from tests.unit import test_fix_scaffold_lack as fsl
from tests.unit._repo import set_keys
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL

REPORT = "junit:build/junit.xml"

#: The suites a measure can hand the plan gate: none measured (the plain
#: ``gate plan``), and the four the schedule's baseline records.
SUITES = ("", "none", "no_report", "passing", "failing")
SUITE_IDS = [suite or "unmeasured" for suite in SUITES]

NOTES = {"notes/tally.md": "# Tally\n\nA helper.\n"}

#: A notes file and a tracked tests file, and no source file (W10, W10b).
TESTS_TRACKED = {"notes/tally.md": "# Tally\n",
                 "tests/test_x.py": "def test_x():\n    assert True\n"}

#: The three commands a scaffold chore would have to configure beside the
#: test command, each with a value a world sets.
OTHER_COMMANDS = {"build": "make", "lint": "ruff check",
                  "format_check": "ruff format --check"}

S = ["scaffold"]
H = ["harness"]
SH = ["scaffold", "harness"]


def _cells(default, **by_suite):
    """One answer a suite: ``default`` everywhere but the named suites
    (``no_report`` spelled as the keyword it is)."""
    cells = {suite: list(default) for suite in SUITES}
    cells.update({suite: list(value) for suite, value in by_suite.items()})
    return cells


#: W1's kind answers the scaffold alone, and both where the suite ran and
#: wrote no report (the toolchain's ground).
W1_KIND = _cells(S, no_report=SH)

#: The worlds by their key: what each is, its files, its ``[commands]`` and
#: the answer of every suite. The base a7f1ae20 answers both lacks in the
#: cells of W1's kind and every other cell as here.
WORLDS = {
    "W1": ("the proof's recipe: a test command and its report alone",
           NOTES, {"test": "true", "test_report": REPORT}, W1_KIND),
    "W2": ("a test command and no report path",
           NOTES, {"test": "true", "test_report": ""}, _cells(SH)),
    "W2b": ("a report path that is no junit: path",
            NOTES, {"test": "true", "test_report": "build/junit.xml"}, _cells(SH)),
    "W3": ("no test command",
           NOTES, {"test": "", "test_report": REPORT}, _cells(SH)),
    "W4": ("a test command, a report and a build command",
           NOTES, {"test": "true", "test_report": REPORT, "build": "make"},
           _cells(SH)),
    "W5": ("a test command, a report and a lint command",
           NOTES, {"test": "true", "test_report": REPORT, "lint": "ruff check"},
           _cells(SH)),
    "W6": ("a test command, a report and a format check",
           NOTES, {"test": "true", "test_report": REPORT,
                   "format_check": "ruff format --check"}, _cells(SH)),
    "W7": ("a codebase with a source file and no tests",
           {"src/module.py": "value = 1\n"},
           {"test": "true", "test_report": REPORT}, _cells(H)),
    "W8": ("past its scaffold: a source file and a tests file",
           {"src/module.py": "value = 1\n",
            "tests/test_module.py": "def test_x():\n    assert True\n"},
           {"test": "true", "test_report": REPORT},
           _cells([], none=H, no_report=H)),
    "W10": ("a tests file tracked and no source file",
            TESTS_TRACKED, {"test": "true", "test_report": REPORT}, W1_KIND),
}

#: W10b (fix-harness-lack-C1-1): W10 with a build, lint or format-check
#: command beside the test command and its report. The base asks the
#: scaffold alone where a tests file is tracked and the suite is not bad, and
#: both at ``none`` and ``no_report``; a configured command keeps that lack
#: and adds none.
WORLDS.update({
    f"W10b-{name}": (f"a tests file tracked, no source file, and a {name} command",
                     TESTS_TRACKED,
                     {"test": "true", "test_report": REPORT, name: value},
                     _cells(S, none=SH, no_report=SH))
    for name, value in OTHER_COMMANDS.items()
})

#: One case a world and a suite, its id ``<world>-<suite>`` (the suite
#: ``unmeasured`` where none is handed).
CASES = [pytest.param(world, suite, id=f"{world}-{suite or 'unmeasured'}")
         for world in WORLDS for suite in SUITES]


def _lacks(root, suite: str = "") -> list:
    from vsdd.config import load

    return PL.lacks(root, load(root / ".factory" / "factory.toml"),
                    measured_suite=suite)


def _world(tmp_path, files: dict, commands: dict, name: str = "proj"):
    """A repository as a person's (one commit, the real init), its
    ``[commands]`` set as the world says and ``[paths].tests`` the
    toolchain file's."""
    root = fsl._repo(tmp_path, files, name=name)
    set_keys(root, "commands", **commands)
    set_keys(root, "paths", tests=["tests/**"])
    return root


@pytest.mark.parametrize("world, suite", CASES)
def test_the_worlds_at_every_suite(tmp_path, world, suite):
    """W1 to W8, W10 and W10b, a case a suite: W1's kind lacks the scaffold
    alone (both at ``no_report``); every other world answers as the base
    does."""
    what, files, commands, cells = WORLDS[world]
    root = _world(tmp_path, files, commands)
    assert _lacks(root, suite) == cells[suite], (world, what, suite)


def _delivered_scaffold_world(tmp_path):
    """W9: a README and a .gitignore, every file configuration; the
    scaffold's repo-setup chore written in the plan of the current cycle."""
    from tests.unit.state_fixtures import open_cycle

    root = _world(tmp_path, {"README.md": "# x\n", ".gitignore": "build/\n"},
                  {"test": "true", "test_report": REPORT})
    open_cycle(root, "c-1")
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    return root


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_w9_before_its_scaffold_is_delivered(tmp_path, suite):
    """W9 before its chore is delivered: W1's kind (the scaffold still
    lacking, the chore a draft)."""
    root = _delivered_scaffold_world(tmp_path)
    assert _lacks(root, suite) == W1_KIND[suite], suite


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_w9_a_delivered_scaffold_of_configuration_keeps_the_harness(tmp_path, suite):
    """W9, the safety net: the scaffold chore delivered and every file still
    configuration — no lack of the scaffold, so the harness clause is the
    base's and a scaffold that wrote no test leaves the lack standing."""
    from vsdd.state.cycles import closure_update

    root = _delivered_scaffold_world(tmp_path)
    closure_update(root, "c-1", "story", "S-0.01",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "0" * 40}))
    assert _lacks(root, suite) == H, suite


# --------------------------------------------------------------------------
# The bound, cell by cell: never more chores than the base, and fewer only
# in W1's kind

#: The file sets of the grid: two whose scaffold is lacking (no source file)
#: and two past it, each with and without a tracked tests file.
GRID_FILES = {
    "notes": NOTES,
    "notes+tests": TESTS_TRACKED,
    "source": {"src/module.py": "value = 1\n"},
    "source+tests": {"src/module.py": "value = 1\n",
                     "tests/test_module.py": "def test_x():\n    assert True\n"},
}

#: The report paths of the grid: a ``junit:`` path, a path that is no
#: ``junit:`` path, none.
GRID_REPORTS = (REPORT, "build/junit.xml", "")


def _base_harness(*, test: str, report: str, tracked_tests: bool, suite: str) -> bool:
    """The base a7f1ae20's harness clause, written out in the test's own
    words: no test command, no ``junit:`` report path, no tests file, or a
    measured suite of ``none`` or ``no_report``."""
    return (not test or not report.startswith("junit:") or not tracked_tests
            or suite in ("none", "no_report"))


def _w1_kind(*, scaffold: bool, test: str, report: str, other: str, suite: str) -> bool:
    """W1's kind: the scaffold lacking, a test command and a ``junit:``
    report path set, no build, lint or format-check command, and the suite
    not ``no_report``."""
    return (scaffold and bool(test) and report.startswith("junit:")
            and not other and suite != "no_report")


@pytest.mark.parametrize("files", list(GRID_FILES))
def test_the_bound_over_a_grid_of_configurations(tmp_path, files):
    """Every configuration of the grid against the base's clause: the test
    command set or not, each report path, no other command or one of build,
    lint and format_check, at every suite. The harness answers as the base
    everywhere but in W1's kind, where it is lifted; the scaffold's answer
    and the order never move. Measured on the base a7f1ae20 and on the
    final tree: 480 cells, the base's own reading of the grid outside W1's
    kind; the first round's clause (the mark 35e0413f) asked the harness in
    the cells of ``notes+tests`` with another command at the suites
    unmeasured, passing and failing."""
    root = _world(tmp_path, GRID_FILES[files], {"test": "true", "test_report": REPORT})
    scaffold = "scaffold" in _lacks(root)
    assert scaffold is files.startswith("notes"), files
    tracked_tests = files.endswith("+tests")
    walked, misses = 0, []
    for test in ("true", ""):
        for report in GRID_REPORTS:
            for other in ("", *OTHER_COMMANDS):
                commands = {"test": test, "test_report": report,
                            **{name: (value if name == other else "")
                               for name, value in OTHER_COMMANDS.items()}}
                set_keys(root, "commands", **commands)
                for suite in SUITES:
                    base = _base_harness(test=test, report=report,
                                         tracked_tests=tracked_tests, suite=suite)
                    lifted = _w1_kind(scaffold=scaffold, test=test, report=report,
                                      other=other, suite=suite)
                    want = (S if scaffold else []) + (H if base and not lifted else [])
                    got = _lacks(root, suite)
                    if got != want:
                        misses.append((test, report, other, suite or "unmeasured",
                                       got, want))
                    walked += 1
    assert walked == 2 * len(GRID_REPORTS) * (1 + len(OTHER_COMMANDS)) * len(SUITES)
    assert misses == [], (files, len(misses), misses)


# --------------------------------------------------------------------------
# W1 and its neighbours through the real commands


def _writing_toolchain() -> str:
    """The proof's toolchain file: a test command that writes its JUnit
    report (the schedule's baseline runs it and keeps the report) and the
    report's path, nothing else of ``[commands]``."""
    writing = "sh -c 'mkdir -p build && echo \"<testsuite/>\" > build/junit.xml'"
    return fsl.TOOLCHAIN.replace('test = "true"', f"test = {json.dumps(writing)}")


def _gate(root, tmp_path) -> dict:
    code, out, err = spp.vsdd(root, "gate", "plan", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert out.strip(), (code, err)
    return json.loads(out)


def _ready_keys(answer: dict) -> list:
    return sorted(one["key"] for one in answer.get("findings") or []
                  if str(one.get("key", "")).startswith("P-READY"))


def _schedule(root, tmp_path) -> dict:
    """The real ``vsdd plan schedule`` of a plan run: the job's worker
    measures the baseline with the real ``gatelib.base_cases``."""
    from vsdd.state.locks import run_begin

    record = run_begin(root, scope="plan", workflow="plan", subject="",
                       session=spp.SESSION_ID, cycle="c-1")
    begun = record["run"]
    run = str(begun["id"] if isinstance(begun, dict) else begun)
    code, out, err = spp.vsdd(root, "plan", "schedule", "--run", run,
                              "--wait", "60", "--json",
                              key=spp.caller_key(root), tmp=tmp_path)
    assert out.strip(), (code, err)
    return json.loads(out)


def _the_proofs_plan(tmp_path, monkeypatch):
    """W1's repository brought to the plan: the real init, the plan survey
    with the proof's toolchain file applied (a test command and its report
    alone)."""
    monkeypatch.setattr(fsl, "TOOLCHAIN", _writing_toolchain())
    root = fsl._repo(tmp_path, NOTES)
    survey = fsl._to_the_plan(root, tmp_path)
    assert survey.get("ok"), survey
    return root


def test_w1_through_the_gate_asks_one_chore(tmp_path, monkeypatch):
    """W1 through the real ``vsdd gate plan`` with a feature story and no
    chore: ``metrics.lacks`` is the scaffold alone and ONE P-READY finding
    asks its chore."""
    root = _the_proofs_plan(tmp_path, monkeypatch)
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01"))
    answer = _gate(root, tmp_path)
    assert answer["metrics"]["lacks"] == S, answer["metrics"]
    assert _ready_keys(answer) == ["P-READY:no_chore:lack: scaffold"], answer


def test_w1_with_the_one_chore_the_gate_passes_and_the_schedule_layers(tmp_path, monkeypatch):
    """W1 with the one chore ``S-0.01`` (repo-setup) and a feature story
    that depends on it: the real ``vsdd gate plan`` passes, and the real
    ``vsdd plan schedule`` measures the suite, passes and stores W-01 = [the
    scaffold], the feature story in W-02."""
    from vsdd.state.cycles import closure_read

    root = _the_proofs_plan(tmp_path, monkeypatch)
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-0.01"]))
    answer = _gate(root, tmp_path)
    assert _ready_keys(answer) == [], answer
    assert answer["passed"] is True, answer.get("failures")
    scheduled = _schedule(root, tmp_path)
    assert scheduled["ok"] is True and scheduled["passed"] is True, scheduled
    assert scheduled["metrics"]["baseline"]["suite"] == "passing", scheduled["metrics"]
    assert scheduled["metrics"]["lacks"] == S, scheduled["metrics"]
    waves = (closure_read(root, "c-1", "plan", "") or {}).get("waves") or {}
    assert waves.get("W-01") == ["S-0.01"], waves
    assert waves.get("W-02") == ["S-1.01"], waves


def test_w1_a_suite_that_wrote_no_report_keeps_the_harness(tmp_path):
    """W1's ``no_report`` cell through the real schedule: the landed
    toolchain file's test command (``true``) runs and writes no report, the
    baseline records ``no_report``, and the harness lack stands beside the
    scaffold — the gate fails on it and no wave is stored, as the base
    does."""
    from vsdd.state.cycles import closure_read

    root = fsl._repo(tmp_path, NOTES)
    survey = fsl._to_the_plan(root, tmp_path)
    assert survey.get("ok"), survey
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-0.01"]))
    # the schedule's baseline runs the command, which writes no report
    # (the job stores ``metrics.baseline`` only when the gate passes)
    scheduled = _schedule(root, tmp_path)
    assert scheduled["metrics"]["lacks"] == SH, scheduled["metrics"]
    assert scheduled["passed"] is False, scheduled
    assert "P-READY:no_chore:lack: harness" in _ready_keys(scheduled), scheduled
    assert not (closure_read(root, "c-1", "plan", "") or {}).get("waves")


@pytest.mark.parametrize("name, commands", [
    ("W2 no report path", {"test_report": ""}),
    ("W3 no test command", {"test": ""}),
    ("W4 a build command", {"build": "make"}),
    ("W5 a lint command", {"lint": "ruff check"}),
    ("W6 a format check", {"format_check": "ruff format --check"}),
])
def test_w2_to_w6_through_the_gate_ask_both_chores(tmp_path, monkeypatch, name, commands):
    """The proof's recipe with one key of ``[commands]`` moved: the real
    ``vsdd gate plan`` names both lacks, two P-READY findings, as the base
    does; with the scaffold chore alone the gate still asks the harness."""
    root = _the_proofs_plan(tmp_path, monkeypatch)
    set_keys(root, "commands", **commands)
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01"))
    answer = _gate(root, tmp_path)
    assert answer["metrics"]["lacks"] == SH, (name, answer["metrics"])
    assert _ready_keys(answer) == ["P-READY:no_chore:lack: harness",
                                   "P-READY:no_chore:lack: scaffold"], name
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    answer = _gate(root, tmp_path)
    assert _ready_keys(answer) == ["P-READY:no_chore:lack: harness"], name
    assert answer["passed"] is False, name


@pytest.mark.parametrize("name", list(OTHER_COMMANDS))
def test_w10b_a_configured_command_beside_a_tracked_test_asks_no_harness(
        tmp_path, monkeypatch, name):
    """W10b through the real commands (fix-harness-lack-C1-1): one commit of
    a notes file and a tests file, the proof's toolchain file with a build,
    lint or format-check command beside the test command and its report.
    The base asks the scaffold alone here; so does the final tree: the real
    ``vsdd gate plan`` reads ``metrics.lacks`` ['scaffold'] and one P-READY
    finding, passes with the scaffold chore ``S-0.01`` (repo-setup) and a
    feature story that depends on it, and the real ``vsdd plan schedule``
    stores W-01 = [the scaffold], the feature story in W-02. The first
    round's clause failed the gate with 'P-READY:no_chore:lack: harness'."""
    from vsdd.state.cycles import closure_read

    toolchain = _writing_toolchain().replace(
        "\n\n[paths]\n", f"\n{name} = \"true\"\n\n[paths]\n", 1)
    assert f'{name} = "true"' in toolchain, toolchain
    monkeypatch.setattr(fsl, "TOOLCHAIN", toolchain)
    root = fsl._repo(tmp_path, TESTS_TRACKED)
    survey = fsl._to_the_plan(root, tmp_path)
    assert survey.get("ok"), survey
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01"))
    answer = _gate(root, tmp_path)
    assert answer["metrics"]["lacks"] == S, (name, answer["metrics"])
    assert _ready_keys(answer) == ["P-READY:no_chore:lack: scaffold"], (name, answer)
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-0.01"]))
    answer = _gate(root, tmp_path)
    assert _ready_keys(answer) == [], (name, answer)
    assert answer["passed"] is True, (name, answer.get("failures"))
    scheduled = _schedule(root, tmp_path)
    assert scheduled["ok"] is True and scheduled["passed"] is True, (name, scheduled)
    assert scheduled["metrics"]["baseline"]["suite"] == "passing", scheduled["metrics"]
    assert scheduled["metrics"]["lacks"] == S, (name, scheduled["metrics"])
    waves = (closure_read(root, "c-1", "plan", "") or {}).get("waves") or {}
    assert waves.get("W-01") == ["S-0.01"], (name, waves)
    assert waves.get("W-02") == ["S-1.01"], (name, waves)


# --------------------------------------------------------------------------
# W11 and W12: a hub's member, and the fast route's readiness


def test_w11_a_hubs_member_answers_by_the_same_rule(tmp_path):
    """W11: at a hub the lacks are measured once a member through the same
    function with the member's own view. A member that is an empty
    repository (notes alone) with a test command and a report alone reads
    ``web: scaffold`` AND ``web: harness`` — the closing round's ruling
    (ORCH-742, way (A)): at a member the base's clause answers, a hub's
    empty member is asked both chores until the hub seen whole is built;
    a member with a source file and no tests reads ``api: harness``, as the
    base does."""
    from tests.unit.hub_project import make_hub
    from tests.unit.test_gate_plan_route import _member_commit
    from vsdd.config import load

    hub = make_hub(tmp_path)
    set_keys(hub, "commands", test="true", test_report=REPORT)
    set_keys(hub, "paths", tests=["tests/**"])
    web = hub / "repos" / "web é"
    (web / "app.py").unlink()
    (web / "notes.md").write_text("# notes\n", encoding="utf-8")
    _member_commit(web, "notes alone")
    config = load(hub / ".factory" / "factory.toml")
    lacks = gate_plan.planned_lacks(hub, config)
    assert "web: scaffold" in lacks, lacks
    assert "web: harness" in lacks, lacks
    assert "api: harness" in lacks, lacks
    assert "api: scaffold" not in lacks, lacks
    # at no_report the empty member's harness stands, as the base's does
    lacks = gate_plan.planned_lacks(hub, config, measured_suite="no_report")
    assert "web: harness" in lacks, lacks


def test_w12_the_fast_routes_readiness(tmp_path):
    """W12: the fast route lists a need per lack through the same function
    (commands/feature-route.md): on W1's repository a trivial route's
    ``readiness`` holds the scaffold's need alone beside the story."""
    from vsdd.gates import feature_route as FR

    root = _world(tmp_path, NOTES, {"test": "true", "test_report": REPORT})
    run = gp.feature_run(root, "trivial")
    delta = gp.delta_file(tmp_path, contracts_changed=[], contracts_added=[])
    with gp.surveys_installed(), gp.modules_installed([("app", ["app/**"], "low")]):
        result = FR.measure(root, "", run, delta_file=str(delta))
    assert result["ok"] is True, result
    assert result["route"] == "trivial", result
    chores = [(one["need"], one["method"]) for one in result["readiness"]
              if one["kind"] == "chore"]
    assert chores == [("scaffold", "repo-setup")], result["readiness"]


# --------------------------------------------------------------------------
# The closing round (ORCH-742 way (A), ORCH-743): the first round's lift
# stands only where a scaffold chore can still run for the root the function
# is handed, and the test command is read stripped where the lift reads it.


def _keys(findings: list) -> list:
    return sorted(one["key"] for one in findings)


def _p_ready(hub, config, suite: str = "", cycle: str = "c-1") -> list:
    return _keys(gate_plan._p_ready({"root": hub, "config": config,
                                     "cycle": cycle, "measured_suite": suite}))


def _empty_member_hub(tmp_path):
    """The hub of W11: one member emptied to notes alone, the hub's
    ``[commands]`` and ``[paths]`` naming the test command and its report."""
    from tests.unit.hub_project import make_hub
    from tests.unit.test_gate_plan_route import _member_commit

    hub = make_hub(tmp_path)
    set_keys(hub, "commands", test="true", test_report=REPORT)
    set_keys(hub, "paths", tests=["tests/**"])
    web = hub / "repos" / "web é"
    (web / "app.py").unlink()
    (web / "notes.md").write_text("# notes\n", encoding="utf-8")
    _member_commit(web, "notes alone")
    return hub


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_the_hubs_empty_member_is_asked_both_chores_before_any_chore(
        tmp_path, suite):
    """ORCH-742 (1), H1's world: at a member the base's clause answers, so
    the empty member is asked its scaffold AND its harness at every suite,
    through ``planned_lacks`` and through the gate's readiness findings."""
    from vsdd.config import load

    hub = _empty_member_hub(tmp_path)
    config = load(hub / ".factory" / "factory.toml")
    lacks = gate_plan.planned_lacks(hub, config, measured_suite=suite)
    assert "web: scaffold" in lacks, (suite, lacks)
    assert "web: harness" in lacks, (suite, lacks)
    keys = _p_ready(hub, config, suite)
    assert "P-READY:no_chore:lack: web: scaffold" in keys, (suite, keys)
    assert "P-READY:no_chore:lack: web: harness" in keys, (suite, keys)


def test_the_hubs_empty_member_is_asked_the_harness_with_its_scaffold_chore(
        tmp_path):
    """ORCH-742 (1), H2's and H3's worlds: the empty member's scaffold
    chore written at the hub (``repo: web``), a draft and then delivered,
    nothing built — the member is asked its harness at every suite, through
    ``planned_lacks`` and through the gate's readiness findings, as the
    base asks."""
    from tests.unit.state_fixtures import open_cycle
    from vsdd.config import load
    from vsdd.state.cycles import closure_update

    hub = _empty_member_hub(tmp_path)
    open_cycle(hub, "c-1")
    chore = fsl._chore("S-0.01", "repo-setup").replace(
        "kind: chore", "kind: chore\nrepo: web", 1)
    gp.write_story(hub, "S-0.01", chore)
    config = load(hub / ".factory" / "factory.toml")
    for stage in ("draft", "delivered"):
        if stage == "delivered":
            closure_update(hub, "c-1", "story", "S-0.01",
                           lambda record: record.setdefault("delivery", {}).update(
                               {"merged_sha": "0" * 40}))
        for suite in SUITES:
            lacks = gate_plan.planned_lacks(hub, config, measured_suite=suite)
            assert "web: harness" in lacks, (stage, suite, lacks)
            keys = _p_ready(hub, config, suite)
            assert "P-READY:no_chore:lack: web: harness" in keys, (stage, suite, keys)


def _descoped_scaffold_world(tmp_path):
    """W9's world with the scaffold chore's closure descoped the way the
    product writes it (state/surveys/units.py::descope): the closure
    carries ``state: closed``, ``closed`` and a truthy ``descoped`` — the
    decision's qualified id — and no ``delivery``."""
    from tests.unit.state_fixtures import open_cycle
    from vsdd.state.cycles import closure_update

    root = _world(tmp_path, {"README.md": "# x\n", ".gitignore": "build/\n"},
                  {"test": "true", "test_report": REPORT})
    open_cycle(root, "c-1")
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    closure_update(root, "c-1", "story", "S-0.01",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-05T21:00:00Z",
                                                 "descoped": "blocked.S-0.01@c-1"}))
    return root


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_descoped_scaffold_chore_asks_the_harness(tmp_path, suite):
    """ORCH-742 (2), O15's world: where the scaffold chore stands descoped
    no chore of its method can still run, the lift is off, and both lacks
    are asked at every suite, as the base asks."""
    root = _descoped_scaffold_world(tmp_path)
    assert _lacks(root, suite) == SH, suite


def test_a_descoped_scaffold_chore_fails_the_gate(tmp_path, monkeypatch):
    """ORCH-742 (2), G6's world: the descoped chore behind a feature story —
    ``gate_plan.evaluate`` and the real ``vsdd gate plan --json`` fail
    asking the harness chore, as the base does."""
    root = _the_proofs_plan(tmp_path, monkeypatch)
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01", depends_on=["S-0.01"]))
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "story", "S-0.01",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-05T21:00:00Z",
                                                 "descoped": "blocked.S-0.01@c-1"}))
    passed, findings, failures, metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False, findings
    assert _keys(findings) == ["P-READY:no_chore:lack: harness"], findings
    assert failures == [
        "the project lacks harness: add a chore story in E-0 with "
        "impl_method: toolchain"], failures
    assert metrics["lacks"] == SH, metrics
    answer = _gate(root, tmp_path)
    assert answer["passed"] is False, answer.get("failures")
    assert _ready_keys(answer) == ["P-READY:no_chore:lack: harness"], answer
    assert answer["metrics"]["lacks"] == SH, answer["metrics"]


def test_a_scaffold_chore_done_in_a_closed_cycle_asks_the_harness(tmp_path):
    """ORCH-742 (2), O18's second cycle and L1: the first cycle's scaffold
    chore delivered and that cycle closed, a second cycle open, the
    repository still without a source file and a test — the lift is off (a
    chore of the scaffold's method stands done in ANY cycle) and both lacks
    are asked, the gate's P-READY finding naming the harness, as the base
    does."""
    from tests.unit.state_fixtures import open_cycle
    from vsdd.config import load
    from vsdd.state.cycles import closure_update, cycle_read, cycle_write

    root = _world(tmp_path, {"README.md": "# x\n", ".gitignore": "build/\n"},
                  {"test": "true", "test_report": REPORT})
    open_cycle(root, "c-1")
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    closure_update(root, "c-1", "story", "S-0.01",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "0" * 40}))
    record = cycle_read(root, "c-1")
    record["closed"] = "2026-12-05T20:00:00Z"
    cycle_write(root, record)
    open_cycle(root, "c-2")
    config = load(root / ".factory" / "factory.toml")
    for suite in SUITES:
        assert _lacks(root, suite) == SH, suite
        keys = _p_ready(root, config, suite, cycle="c-2")
        assert "P-READY:no_chore:lack: harness" in keys, (suite, keys)


@pytest.mark.parametrize("blank", ["   ", "\t", "\n"])
@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_blank_test_command_is_no_command_for_the_lift(tmp_path, blank,
                                                         suite):
    """ORCH-743, O12's world: a test command of blanks alone is no test
    command where the lift reads it — on an empty repository both lacks are
    asked at every suite, as the base asks."""
    root = _world(tmp_path, NOTES, {"test": blank, "test_report": REPORT})
    assert _lacks(root, suite) == SH, (repr(blank), suite)


@pytest.mark.parametrize("blank", ["   ", "\t", "\n"])
def test_a_blank_test_command_past_the_scaffold_answers_as_the_base(
        tmp_path, blank):
    """ORCH-743, the boundary: past the scaffold the base's clause keeps the
    value it reads — a blank command answers [] at the suites unmeasured,
    passing and failing and the harness at ``none`` and ``no_report``, cell
    for cell as the base; stripping the else branch's value would ask a
    chore the base does not ask."""
    files = {"src/module.py": "value = 1\n",
             "tests/test_module.py": "def test_x():\n    assert True\n"}
    root = _world(tmp_path, files, {"test": blank, "test_report": REPORT})
    want = {"": [], "none": H, "no_report": H, "passing": [], "failing": []}
    for suite in SUITES:
        assert _lacks(root, suite) == want[suite], (repr(blank), suite)


# --------------------------------------------------------------------------
# The guard's own clauses, each pinned against its break
# (fix-harness-lack-r2-C1-1, fix-harness-lack-r2-C1-2): the function answers
# by these clauses in the measured worlds already; the tests make a break of
# each clause move a measured world.


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_members_own_factory_folder_keeps_the_member_at_the_base(
        tmp_path, suite):
    """The configuration's own file, clause (1)'s second half: a member's
    checkout that carries a ``.factory`` folder of its own satisfies the
    state tree, so the fold rests on the configuration's file — the
    member's view names the HUB'S ``factory.toml``, which does not lie
    under the member's checkout, no lift answers, and the empty member is
    asked both chores at every suite, as the base asks."""
    from vsdd.config import load

    hub = _empty_member_hub(tmp_path)
    web = hub / "repos" / "web é"
    (web / ".factory").mkdir()
    (web / ".factory" / "factory.toml").write_text(
        '[commands]\ntest = "true"\ntest_report = "%s"\n\n[paths]\n'
        "tests = [\"tests/**\"]\n" % REPORT, encoding="utf-8")
    config = load(hub / ".factory" / "factory.toml")
    lacks = gate_plan.planned_lacks(hub, config, measured_suite=suite)
    assert "web: scaffold" in lacks, (suite, lacks)
    assert "web: harness" in lacks, (suite, lacks)
    keys = _p_ready(hub, config, suite)
    assert "P-READY:no_chore:lack: web: scaffold" in keys, (suite, keys)
    assert "P-READY:no_chore:lack: web: harness" in keys, (suite, keys)


@pytest.mark.parametrize("descoped", [False, True],
                         ids=["delivered", "descoped"])
@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_toolchain_chore_done_or_descoped_does_not_stop_the_lift(
        tmp_path, descoped, suite):
    """The method check of clause (2), O16's world: beside the draft
    scaffold chore ``S-0.01`` a chore of ANOTHER method — the toolchain's
    ``S-0.02`` — delivered, and once more descoped, stops nothing: the
    project reads the scaffold alone at the suites unmeasured, none,
    passing and failing and both lacks at ``no_report``, as the base asks.
    (At ``no_report`` no readiness finding stands: the draft ``S-0.01``
    meets the scaffold and the done ``S-0.02`` meets the harness.)"""
    from tests.unit.state_fixtures import open_cycle
    from vsdd.config import load
    from vsdd.state.cycles import closure_update

    root = _world(tmp_path, {"README.md": "# x\n", ".gitignore": "build/\n"},
                  {"test": "true", "test_report": REPORT},
                  name="descoped" if descoped else "delivered")
    open_cycle(root, "c-1")
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    gp.write_story(root, "S-0.02", fsl._chore("S-0.02", "toolchain"))
    if descoped:
        closure_update(root, "c-1", "story", "S-0.02",
                       lambda record: record.update({"state": "closed",
                                                     "closed": "2026-12-05T21:00:00Z",
                                                     "descoped": "blocked.S-0.02@c-1"}))
    else:
        closure_update(root, "c-1", "story", "S-0.02",
                       lambda record: record.setdefault("delivery", {}).update(
                           {"merged_sha": "0" * 40}))
    assert _lacks(root, suite) == W1_KIND[suite], (descoped, suite)
    config = load(root / ".factory" / "factory.toml")
    assert gate_plan.planned_lacks(root, config,
                                   measured_suite=suite) == W1_KIND[suite], suite
    if suite == "no_report":
        assert _p_ready(root, config, suite) == [], (descoped, suite)


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_delivered_feature_story_is_no_scaffold_chore(tmp_path, suite):
    """The kind check of clause (2): a delivered story of ANOTHER kind that
    carries the scaffold's method — a feature with ``impl_method:
    repo-setup`` — does not stop the lift: W1's answer at every suite
    (the scaffold alone, both at ``no_report``), as the base asks."""
    from tests.unit.state_fixtures import open_cycle
    from vsdd.config import load
    from vsdd.state.cycles import closure_update

    root = _world(tmp_path, NOTES, {"test": "true", "test_report": REPORT},
                  name="feature-method")
    open_cycle(root, "c-1")
    gp.write_story(root, "S-1.01", gp.story_md("S-1.01").replace(
        "status: draft", "status: draft\nimpl_method: repo-setup"))
    closure_update(root, "c-1", "story", "S-1.01",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "0" * 40}))
    assert _lacks(root, suite) == W1_KIND[suite], suite
    config = load(root / ".factory" / "factory.toml")
    assert gate_plan.planned_lacks(root, config,
                                   measured_suite=suite) == W1_KIND[suite], suite
    keys = _p_ready(root, config, suite)
    assert ("P-READY:no_chore:lack: scaffold" in keys) is True, (suite, keys)
    assert ("P-READY:no_chore:lack: harness" in keys) is (suite == "no_report"), keys


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_scaffold_chore_descoped_in_a_closed_cycle_still_stops_the_lift(
        tmp_path, suite):
    """The descope of clause (2) read over every cycle, not the open ones:
    the scaffold chore descoped in ``c-1``, that cycle closed, ``c-2``
    open — the lift stays off, both lacks are asked at every suite, and the
    gate's readiness findings of ``c-2`` name the harness, as the base
    asks."""
    from tests.unit.state_fixtures import open_cycle
    from vsdd.config import load
    from vsdd.state.cycles import closure_update, cycle_read, cycle_write

    root = _world(tmp_path, {"README.md": "# x\n", ".gitignore": "build/\n"},
                  {"test": "true", "test_report": REPORT}, name="closed-descope")
    open_cycle(root, "c-1")
    gp.write_story(root, "S-0.01", fsl._chore("S-0.01", "repo-setup"))
    closure_update(root, "c-1", "story", "S-0.01",
                   lambda record: record.update({"state": "closed",
                                                 "closed": "2026-12-05T21:00:00Z",
                                                 "descoped": "blocked.S-0.01@c-1"}))
    record = cycle_read(root, "c-1")
    record["closed"] = "2026-12-05T21:30:00Z"
    cycle_write(root, record)
    open_cycle(root, "c-2")
    config = load(root / ".factory" / "factory.toml")
    assert _lacks(root, suite) == SH, suite
    assert gate_plan.planned_lacks(root, config,
                                   measured_suite=suite) == SH, suite
    keys = _p_ready(root, config, suite, cycle="c-2")
    assert "P-READY:no_chore:lack: harness" in keys, (suite, keys)


@pytest.mark.parametrize("suite", SUITES, ids=SUITE_IDS)
def test_a_checkout_without_a_state_tree_lifts_nothing_without_a_path(
        tmp_path, suite):
    """The state tree, clause (1)'s first half, with the one configuration
    the product never hands: a member's checkout (no ``.factory`` of its
    own) measured with a configuration built by ``config.loads``, whose
    ``path`` is None, so the configuration's own file cannot decide. The
    state tree decides there: no lift answers, and the base's clause asks
    both lacks at every suite."""
    from vsdd.config import loads

    hub = _empty_member_hub(tmp_path)
    web = hub / "repos" / "web é"
    # the clone keeps its origin (the integration head reads it) and its
    # configuration stands with CI arranged, so only the two readiness
    # lacks answer
    text = ('schema = 1\n\n[commands]\ntest = "true"\ntest_report = "%s"\n\n'
            '[paths]\nsource = ["**"]\ntests = ["tests/**"]\n\n[delivery]\n'
            'mode = "local"\nci = "required"\n\n[branches]\n'
            'integration = "main"\n' % REPORT)
    assert PL.lacks(web, loads(text), measured_suite=suite) == SH, suite
