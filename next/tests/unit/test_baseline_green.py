"""Green with a baseline (the widen plan's 1.4 O3, O4, O5; R1, R2; D4 to D8;
3.5). The sample product carries the fake tools from its first commit, so the
base report is measured with the same suite the story's head reports."""

import json
import shutil
import sys
import time
from pathlib import Path

from tests.unit import gate_project, story_ready
from tests.unit._repo import set_keys
from tests.unit.baseline_project import FAKE_SUITE, FAKE_LINT
from tests.unit.gate_project import STORY, run_gate
from tests.unit.test_gate_green import IMPL
from vsdd.gates import baseline as BL
from vsdd.state.cycles import cycle_read, cycle_write, closure_read

NEXT = Path(__file__).resolve().parents[2]
LINTY = "linty"


def suite(*cases, exit=None):
    spec = {"cases": list(cases)}
    codes = [one["outcome"] != "pass" for one in cases]
    spec["exit"] = exit if exit is not None else (1 if any(codes) else 0)
    return spec


def case(classname, name, outcome="pass", etype=None):
    one = {"classname": classname, "name": name, "outcome": outcome}
    if etype:
        one["etype"] = etype
    return one


FLAKE_CLASS = "tests.test_stats.TestMean"
FROZEN_ID = "tests.test_stats.TestMean::test_mean_single_value"
INHERITED_ID = "tests.mod::Suite::test_inherited"
STRANGER_ID = "tests.mod::Suite::test_stranger"


def make(tmp_path, *, name="proj", base_suite=None, lint=None, admit=True):
    """The sample product with the fake tools committed from the start; the
    story admitted on top; `commands.test` the fake suite."""
    product = tmp_path / "sample"
    shutil.copytree(gate_project.SAMPLE, product,
                    ignore=shutil.ignore_patterns(".factory", "build"))
    (product / "tools" / "fake_suite.py").write_text(FAKE_SUITE, encoding="utf-8")
    (product / "tools" / "fake_lint.py").write_text(FAKE_LINT, encoding="utf-8")
    (product / "suite.json").write_text(
        json.dumps(base_suite if base_suite is not None
                   else suite(case(FLAKE_CLASS, "test_mean_single_value"))),
        encoding="utf-8")
    (product / "findings.json").write_text(json.dumps(lint or {}), encoding="utf-8")
    root = story_ready.make_project(tmp_path / "proj", product=product, story=STORY,
                                    cycle="c-1")
    keys = dict(test=f"{sys.executable} tools/fake_suite.py",
                test_report="junit:build/junit.xml",
                build="", format_check="", ui_check="", docs_check="")
    if lint is not None:
        keys.update(lint=f"{sys.executable} tools/fake_lint.py",
                    lint_report="sarif:build/lint.sarif")
    set_keys(root, "commands", **keys)
    key = gate_project.write_caller(root, IMPL)
    env = {"HOME": str(tmp_path), "VSDD_CALLER": key}
    run = admit_story(root, env) if admit else ""
    return root, run, env


def admit_story(root, env) -> str:
    """The survey that admits the story and records its base."""
    code, out, err = story_ready.run_vsdd(root, "survey", "story", "--subject", STORY,
                                          "--json", environ=env)
    assert code == 0, err
    return json.loads(out).get("run_id", "")


def story_base(root) -> str:
    closure = closure_read(root, "c-1", "story", STORY) or {}
    return closure["delivery"]["base"]


def red_passes(root, run, env, head_suite, findings=None):
    """The story's first commit (the sample's stub and tests) plus the head
    suite; the red gate passes and its record is the story's own."""
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_WITH_STUB,
                                     "tests/test_blade.py": gate_project.NEW_TESTS,
                                     "suite.json": json.dumps(head_suite),
                                     "findings.json": json.dumps(findings or {})},
                              "the story's first commit")
    if findings is not None:
        set_keys(root, "commands", lint=f"{sys.executable} tools/fake_lint.py",
                 lint_report="sarif:build/lint.sarif")
    code, red, _err = run_gate(root, "gate", "red", "--story", STORY, "--run", run, env=env)
    assert code == 0 and red["passed"] is True, red["failures"]
    return red


def name_baseline(root, *, head, take=True, lint=None):
    """The cycle names `ingest`, and the record is measured at the story's
    base through a real job (`BL.take` in a real job, the fixture's rule)."""
    record = cycle_read(root, "c-1") or {}
    record["baseline"] = "ingest"
    cycle_write(root, record)
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    if take:
        taken = BL.take_job(root, "ingest", base, wait=180)
        assert taken.get("ok") is True, taken.get("error")
    return base


def green(root, run, env, *, wait=180):
    """The green gate called until its answer reads past `pending`, a
    bounded number of times inside `wait` (WR-release-F1-2, the way
    test_release_cmd.py's `_finished` recalls the release): the gate's job
    can still be running when the first answer is read -- the answer then
    reads `pending`, and the caller's next key meets a KeyError."""
    deadline = time.monotonic() + wait
    for _round in range(8):
        code, answer, err = run_gate(root, "gate", "green", "--story", STORY,
                                     "--run", run, env=env)
        if not (answer.get("state") == "pending" and answer.get("ok")):
            break
        if time.monotonic() > deadline:
            break
    return code, answer, err


def test_inherited_passes(tmp_path):
    """O3: an inherited failing test and a failing lint pass; the lint note
    is carried in the metrics."""
    root, run, env = make(
        tmp_path,
        base_suite=suite(case(FLAKE_CLASS, "test_mean_single_value"),
                         case("tests.mod", "Suite::test_inherited", "fail")))
    # the baseline's own take is served with a broken lint: its part is
    # `exit` 1, the tests part is `ids` with the inherited identity
    from tests.unit._repo import set_keys as sk
    sk(root, "commands", lint=f"{sys.executable} -c 'import sys; sys.exit(1)'",
       lint_report="sarif:build/lint.sarif")
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_inherited", "fail"),
        case("tests.mod", "Suite::test_story_own", "fail"),
    ))
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    taken = BL.take_job(root, "ingest", base, wait=180)
    assert taken["ok"] is True, taken.get("error")
    name_baseline(root, head=base, take=False)
    assert cycle_read(root, "c-1")["baseline"] == "ingest"

    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_inherited", "fail"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert result["metrics"]["inherited"] == 1
    assert result["metrics"]["baseline"] == "ingest"
    assert any("cannot fail this gate" in one for one in result["metrics"]["notes"])
    record = json.loads(Path(result["evidence"]).read_text())
    assert record["flaky"] == []


def test_flaky_once(tmp_path):
    """O3 and D5: a failing stranger that the base report knows is rerun once;
    it passes there and lands in `flaky`, in the result, the record and the
    first report's copy."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case(FLAKE_CLASS, "test_flaky_second_run")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case(FLAKE_CLASS, "test_flaky_second_run", "fail"),
        case("tests.mod", "Suite::test_story_own", "fail"),
    ))
    head = _head(root)
    name_baseline(root, head=head)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(dict(
                                         suite(case(FLAKE_CLASS, "test_mean_single_value"),
                                               case("tests.mod", "Suite::test_story_own"),
                                               case(FLAKE_CLASS, "test_flaky_second_run", "fail")),
                                         flake="test_flaky_second_run"))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert result["flaky"] == [f"{FLAKE_CLASS}::test_flaky_second_run"]
    record = json.loads(Path(result["evidence"]).read_text())
    assert record["flaky"] == result["flaky"]
    copy = Path(result["evidence"]).with_suffix(".xml")
    text = copy.read_text()
    assert "test_flaky_second_run" in text and "<failure" in text  # the first report
    cached = green(root, run, env)[1]
    assert cached["flaky"] == result["flaky"]


def _head(root) -> str:
    from vsdd.state.store import git
    return git(Path(root), "rev-parse", "HEAD").strip()


def test_new_failure(tmp_path):
    """R1: a test the baseline does not list and the base report does not
    know fails the gate as new, with no rerun."""
    root, run, env = make(tmp_path)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail"),
    ))
    name_baseline(root, head=_head(root))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_stranger", "fail")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert f"failed: {STRANGER_ID}" in result["failures"]
    assert result["flaky"] == [] and result["metrics"]["inherited"] == 0


def test_own_no_rerun(tmp_path):
    """R1: the story's own failing test is new outright — no rerun (D5)."""
    root, run, env = make(tmp_path)
    own_identity = "tests.mod::Suite::test_story_own"
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail"),
    ))
    red_record = _red_tests(root)
    assert own_identity in red_record
    name_baseline(root, head=_head(root))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own", "fail")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert f"failed: {own_identity}" in result["failures"]
    assert result["flaky"] == []


def _red_tests(root) -> list:
    from vsdd.state.gate_evidence import evidence
    record = evidence(root, "red", STORY)
    return record.get("tests", [])


def test_fixed_then_regressed(tmp_path):
    """D4: a baseline test the base report shows passing — an earlier story
    fixed it between the baseline's commit and the story's base — is no
    longer inherited; failing again it is new."""
    root, _run, env = make(tmp_path, admit=False, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_inherited", "fail")))
    c0 = _head(root)  # the baseline's commit: the suite fails there
    BL.create(root, "ingest", head=c0)
    taken = BL.take_job(root, "ingest", c0, wait=180)
    assert taken["ok"] is True and taken["parts"]["tests"]["count"] == 1
    record = cycle_read(root, "c-1") or {}
    record["baseline"] = "ingest"
    cycle_write(root, record)
    # an earlier story fixes the test on the integration branch: the story's
    # base is this later commit, where the report shows it passing
    (root / "suite.json").write_text(json.dumps(suite(
        case(FLAKE_CLASS, "test_mean_single_value"))), encoding="utf-8")
    _commit_integration(root, "an earlier story fixes the test")
    run = admit_story(root, env)
    assert story_base(root) != c0

    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_inherited", "fail"),
    ))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_inherited", "fail")))},
                              "the fix regresses it")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert f"failed: {INHERITED_ID}" in result["failures"]
    assert result["metrics"]["inherited"] == 0


def _commit_integration(root, message: str) -> str:
    import subprocess

    done = subprocess.run(["git", "add", "-A"], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    done = subprocess.run(["git", "commit", "-qm", message], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return _head(root)


def test_suite_exit(tmp_path):
    """D6: with a baseline the suite's exit code fails the gate only when the
    report lists no failed case."""
    root, run, env = make(tmp_path)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_other", "fail"),
    ))
    name_baseline(root, head=_head(root))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         exit=1))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert any("commands.test failed (exit 1)" in one for one in result["failures"])

    # with a failed case the case lines speak and the exit line is silent
    gate_project.commit_story(root, {"suite.json": json.dumps(suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_stranger", "fail"), exit=1))}, "again")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert not any("commands.test failed" in one for one in result["failures"])
    assert f"failed: {STRANGER_ID}" in result["failures"]


def test_line_tie(tmp_path):
    """D8: the comparison rebuilds the `failed:` lines — inherited kept,
    cleared dropped — the one tie between the two line builders."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_inherited", "fail")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_inherited", "fail"),
        case("tests.mod", "Suite::test_stranger", "fail"),
        case("tests.mod", "Suite::test_story_own", "fail"),
    ))
    name_baseline(root, head=_head(root))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_inherited", "fail"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    lines = result["failures"]
    # the wording of the surviving lines is the helpers' one spelling (D8)
    from vsdd.gates.gatelib import _line_failed

    assert [one for one in lines if one.startswith("failed: ")] == [
        _line_failed(STRANGER_ID)]
    assert not any(one.startswith("commands.") for one in lines)
    assert f"failed: {INHERITED_ID}" not in lines  # inherited: not the gate's failure
    assert result["metrics"]["inherited"] == 1


def test_lint_new_and_was_clean(tmp_path, monkeypatch):
    """R2: a new finding is named; a lint that failed at the baseline passes;
    a lint that was clean fails when it now reports."""
    root, run, env = make(tmp_path, lint={})
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")), findings={
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}]})
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    BL.take_job(root, "ingest", base, wait=180)
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "findings.json": json.dumps({
                                         "linty": [
                                             {"rule": "R1", "path": "src/mod.py", "line": 1},
                                             {"rule": "R2", "path": "src/mod.py", "line": 2}]}),
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix, with one more finding")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert "new lint finding: linty R2 src/mod.py:2" in result["failures"]
    assert not any("commands.lint failed" in one for one in result["failures"])

    # the moved finding (40 lines lower) is the same finding: the baseline
    # is replaced at a head whose report carries it there, and green passes
    moved = {"linty": [{"rule": "R1", "path": "src/mod.py", "line": 41}]}
    gate_project.commit_story(root, {"findings.json": json.dumps(moved),
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the finding moves")
    (root / "findings.json").write_text(json.dumps(moved), encoding="utf-8")
    _commit_integration(root, "the finding moves on the integration branch too")
    import vsdd.state.decisions as decisions

    monkeypatch.setattr(decisions, "spec_approved", lambda project: (False, "draft"))
    BL.create(root, "ingest", head=_head(root), replace=True)
    BL.take_job(root, "ingest", _head(root), wait=180)
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]


def test_exit_mode_note(tmp_path):
    """A baseline whose suite is only an exit status: only the story's own
    tests fail, and the note says so (D4)."""
    root, run, env = make(tmp_path)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    from tests.unit._repo import set_keys as sk
    sk(root, "commands", test=f"{sys.executable} -c 'import sys; sys.exit(1)'")
    BL.take_job(root, "ingest", base, wait=180)
    sk(root, "commands", test=f"{sys.executable} tools/fake_suite.py")
    name_baseline(root, head=base, take=False)
    from vsdd.state.gate_evidence import evidence_dir

    kept = evidence_dir(root, "_base") / f"{base[:12]}.xml"
    if kept.is_file():
        kept.unlink()  # no parsable kept base report: the exit part is not taken again
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own"),
                                         case("tests.mod", "Suite::test_stranger", "fail")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert any("cannot fail this gate" in one for one in result["metrics"]["notes"])


def test_takes_at_base(tmp_path):
    """O4: the first green after the commands were filled in takes the parts
    at the story's base (D3) — and compares against what it took: a stranger
    that passes at the base and fails at the head is new (the review's
    finding 1 part 3)."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_stranger")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_stranger"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    BL.create(root, "ingest", head=base)  # every part none: nobody measured
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_stranger", "fail"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert f"failed: {STRANGER_ID}" in result["failures"]  # the taken record judged it
    record = BL.read(root, "ingest")
    assert record.parts["tests"].mode in ("exit", "ids")
    assert record.parts["tests"].at == base  # taken at the base, not at the head
    assert result["metrics"]["baseline"] == "ingest"


def test_unset_parts_are_not_taken_again(tmp_path):
    """A part whose command is unset is not measured again: a green of a
    story cut from a base later than the record's commit leaves the record
    byte-identical, still pointing at the commit it was measured at (D2, the
    review's finding 1 part 2)."""
    root, _run, env = make(tmp_path, admit=False)
    c0 = _head(root)
    BL.create(root, "ingest", head=c0)
    taken = BL.take_job(root, "ingest", c0, wait=180)
    assert taken["ok"] is True, taken.get("error")
    # the story is cut from a later base; lint, format and scan stay unset
    (root / "suite.json").write_text(json.dumps(suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_extra"))), encoding="utf-8")
    _commit_integration(root, "the base moves past the record's commit")
    run = admit_story(root, env)
    assert story_base(root) != c0
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_extra"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    # the cycle names the record measured at c0, before the story's base
    record = cycle_read(root, "c-1") or {}
    record["baseline"] = "ingest"
    cycle_write(root, record)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    summary = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    before = summary.read_bytes()
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert summary.read_bytes() == before  # no part rose: the record is still
    record = BL.read(root, "ingest")
    assert all(part.at == c0 for part in record.parts.values())


def test_lint_no_report(tmp_path):
    """A lint in `ids` whose command runs green and writes no SARIF fails the
    gate: the failed verdict speaks for itself when no exit line survives
    (D7, the review's finding 2 part 1)."""
    root, run, env = make(tmp_path, lint={})
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")), findings={
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}]})
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    taken = BL.take_job(root, "ingest", base, wait=180)
    assert taken["ok"] is True and taken["parts"]["lint"]["mode"] == "ids"
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    set_keys(root, "commands", lint=f"{sys.executable} -c 'pass'")  # exit 0, no SARIF
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "no readable lint report at build/lint.sarif" in result["failures"]


def test_rerun_without_report(tmp_path):
    """D5: a rerun whose second run writes no readable report is no rescue —
    every rerun identity is new, the answer says why, and the record's copy
    is still the first report (the review's finding 3)."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case(FLAKE_CLASS, "test_flaky_second_run")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case(FLAKE_CLASS, "test_flaky_second_run", "fail"),
        case("tests.mod", "Suite::test_story_own", "fail"),
    ))
    name_baseline(root, head=_head(root))
    # the head's suite fails the flake on the first run and, the vanish marker
    # set, writes no report on the second: the rerun answers none. The story's
    # own test fails too, and keeps its line beside the rerun's (C1-2).
    head_spec = dict(suite(case(FLAKE_CLASS, "test_mean_single_value"),
                           case("tests.mod", "Suite::test_story_own", "fail"),
                           case(FLAKE_CLASS, "test_flaky_second_run", "fail"),
                           exit=1),
                     flake="test_flaky_second_run",
                     vanish="test_flaky_second_run")
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(head_spec)},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert f"failed: {FLAKE_CLASS}::test_flaky_second_run" in result["failures"]
    assert "failed: tests.mod::Suite::test_story_own" in result["failures"]
    assert any("second run wrote no JUnit report" in one for one in result["failures"])
    xml = Path(result["evidence"]).with_suffix(".xml")
    assert "<failure" in xml.read_text()  # the copy is the first report


def test_scan_not_judged(tmp_path):
    """Green never runs `commands.scan`, so the scan part is not judged at
    green: no failure and no note of it (the review's finding 2 part 3)."""
    finding = {"linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}]}
    root, run, env = make(tmp_path, lint=finding)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    set_keys(root, "commands",
             scan=f"{sys.executable} tools/fake_lint.py build/scan.sarif",
             scan_report="sarif:build/scan.sarif")
    taken = BL.take_job(root, "ingest", base, wait=180)
    assert taken["ok"] is True and taken["parts"]["scan"]["mode"] == "ids"
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True, result["failures"]
    assert not any("scan" in one for one in result["metrics"]["notes"])


def test_stale_sarif_not_read(tmp_path):
    """D7: each findings report is deleted before its command runs — a report
    a killed earlier run left behind is never read as today's (the review's
    finding 2 part 4)."""
    root, run, env = make(tmp_path, lint={})
    config = _config_of(root)
    tree = tmp_path / "somewhere-else"
    tree.mkdir()
    (tree / "build").mkdir()
    (tree / "build" / "lint.sarif").write_text("{}", encoding="utf-8")
    spec = {"worktree": str(tree), "config": config}
    from vsdd.gates.gatelib import _drop_finding_reports

    _drop_finding_reports(spec)
    assert not (tree / "build" / "lint.sarif").exists()


def _config_of(root):
    from vsdd.config import load

    return load(root / ".factory" / "factory.toml")


def test_stale_sarif_dropped_before_commands(tmp_path):
    """D7's before, through the green gate itself: a stale SARIF a killed
    earlier run left in the story worktree (an ignored path, so the tree is
    clean) is deleted before the lint command runs — and today's lint writes
    none, so the gate fails with the no-readable-report line (the review's
    finding 2 part 4)."""
    root, run, env = make(tmp_path, lint={})
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")), findings={
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}]})
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    taken = BL.take_job(root, "ingest", base, wait=180)
    assert taken["ok"] is True and taken["parts"]["lint"]["mode"] == "ids"
    name_baseline(root, head=base, take=False)
    gate_project.commit_story(root, {".gitignore": "build/\n"},
                              "the build output is ignored")
    tree = gate_project.worktree_of(root, STORY)
    stale = {"runs": [{"tool": {"driver": {"name": "linty"}},
                       "results": [{"ruleId": "R1", "locations": [{
                           "physicalLocation": {
                               "artifactLocation": {"uri": "src/mod.py"},
                               "region": {"startLine": 1}}}]}]}]}
    (tree / "build").mkdir(exist_ok=True)
    (tree / "build" / "lint.sarif").write_text(json.dumps(stale), encoding="utf-8")
    set_keys(root, "commands", lint=f"{sys.executable} -c 'pass'")  # exit 0, no SARIF
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False, result["failures"]
    assert "no readable lint report at build/lint.sarif" in result["failures"]


def test_unjudged_part_lines_survive():
    """A part the comparison cannot judge keeps its command's failure line:
    a check may not pass because it could not be measured (the review's
    finding C1-1)."""
    from types import SimpleNamespace

    from tests.unit.test_baseline_record import HEAD as COMMIT

    from vsdd.gates.gatelib import _with_baseline

    record = BL.Baseline(
        name="ingest", head=COMMIT, release_tag="", facts={},
        parts={"tests": BL.Part(name="tests", mode="ids", at=COMMIT, exit=0, count=0,
                                ids=BL.Counter(), sample=[], reason="")},
        contracts=frozenset())
    spec = {"worktree": "t", "base": COMMIT, "head": COMMIT, "story": "s",
            "cycle": "_standing",
            "config": SimpleNamespace(command=lambda key: "", get=lambda *a: None)}
    applied = _with_baseline(
        None, spec, record, ["commands.lint failed (exit 1)"], {}, {"lint": 1},
        None, "build/junit.xml", [], {})
    failures, _flaky, name = applied
    assert name == "ingest"
    assert "commands.lint failed (exit 1)" in failures


def test_no_baseline_unchanged(tmp_path):
    """O5: with no baseline named the gate is unchanged — no private metric
    reaches the result."""
    root, run, env = make(tmp_path)
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_story_own")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 0 and result["passed"] is True
    assert result["metrics"]["baseline"] == ""
    for private in ("_baseline", "_cases", "_codes", "baseline_error"):
        assert private not in result["metrics"]


def test_corrupt_is_strict(tmp_path):
    """3.5: after `BaselineError("corrupt")` the gate is strict and says so."""
    root, run, env = make(tmp_path)
    red_passes(root, run, env, suite(case(FLAKE_CLASS, "test_mean_single_value"),
                                     case("tests.mod", "Suite::test_stranger", "fail")))
    base = story_base(root)
    BL.create(root, "ingest", head=base)
    name_baseline(root, head=base, take=False)
    summary = root / ".factory" / "cycles" / "_standing" / "units" / "ingest.json"
    stored = json.loads(summary.read_text())
    stored["baseline"]["parts"] = {"tests": {"mode": "wat"}}
    summary.write_text(json.dumps(stored))
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_stranger", "fail")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert "baseline_error" in result["metrics"]
    assert f"failed: {STRANGER_ID}" in result["failures"]


def test_tag_is_strict(tmp_path):
    """1.3: a release tag's record is a later unit's; strict as built."""
    root, run, env = make(tmp_path)
    red_passes(root, run, env, suite(case(FLAKE_CLASS, "test_mean_single_value"),
                                     case("tests.mod", "Suite::test_stranger", "fail")))
    record = cycle_read(root, "c-1") or {}
    record["baseline"] = "v1.2.0"  # a tag, not a source row
    cycle_write(root, record)
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(suite(
                                         case(FLAKE_CLASS, "test_mean_single_value"),
                                         case("tests.mod", "Suite::test_stranger", "fail")))},
                              "the fix")
    code, result, _err = green(root, run, env)
    assert code == 1 and result["passed"] is False
    assert result["metrics"]["baseline"] == "not applied"
    assert f"failed: {STRANGER_ID}" in result["failures"]


def test_killed_before_write_back(tmp_path):
    """5.2 (4): a kill after the second run, before the write-back, writes no
    record; the gate's own report is deleted before it runs, so the next
    green measures again and the flaky answer stands."""
    root, run, env = make(tmp_path, base_suite=suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case(FLAKE_CLASS, "test_flaky_second_run")))
    red_passes(root, run, env, suite(
        case(FLAKE_CLASS, "test_mean_single_value"),
        case(FLAKE_CLASS, "test_flaky_second_run", "fail"),
        case("tests.mod", "Suite::test_story_own", "fail")))
    name_baseline(root, head=_head(root))
    head_spec = dict(suite(case(FLAKE_CLASS, "test_mean_single_value"),
                           case("tests.mod", "Suite::test_story_own"),
                           case(FLAKE_CLASS, "test_flaky_second_run", "fail"),
                           exit=0),
                     flake="test_flaky_second_run")
    gate_project.commit_story(root, {"tally/blade.py": gate_project.BLADE_FIXED,
                                     "suite.json": json.dumps(head_spec)},
                              "the fix")
    from vsdd.state.gate_evidence import evidence_dir

    first = green(root, run, env)[1]
    xml = Path(first["evidence"]).with_suffix(".xml")
    # the record's copy is the first report: it holds the failure the second
    # run did not
    assert "<failure" in xml.read_text()
    xml.unlink()
    second = green(root, run, env)[1]  # the cached record needs its report: remeasured
    assert second["passed"] is True, (second["failures"], second.get("metrics"))
    assert (evidence_dir(root, STORY) / f"green.{second['sha'][:12]}.xml").is_file()
