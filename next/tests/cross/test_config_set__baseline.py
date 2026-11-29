"""The `commands` report keys against the baseline (promise P12): the keys
`commands.{lint,format,scan}_report` are `sarif:<path>` strings the
configuration schema types (config-set), and the baseline's judgement reads
them: a finding the baseline lists — moved to another line, the identity
unchanged — is not new.

Written by `baseline` (the consumer); it runs once both units are on the
stack. The fixture is `U/baseline_project` (the record made only through
`BL.create`, `BL.take` in a real job and `runs.run_open`)."""

import json
import shutil
import subprocess
import sys

from tests.unit import baseline_project
from tests.unit.baseline_project import FAKE_LINT, FAKE_SUITE
from tests.unit._repo import set_keys
from tests.unit.gate_project import SAMPLE, STORY
from tests.unit import story_ready
from vsdd.config import load
from vsdd.gates import baseline as BL


def test_moved_inherited_finding_passes(tmp_path, monkeypatch):
    """The report key the configuration types feeds the record; a finding the
    baseline lists, moved to another line, is not new (the widen plan's D7)."""
    import vsdd.state.decisions as decisions

    monkeypatch.setattr(decisions, "spec_approved", lambda project: (False, "draft"))

    product = tmp_path / "sample"
    shutil.copytree(SAMPLE, product, ignore=shutil.ignore_patterns(".factory", "build"))
    (product / "tools" / "fake_suite.py").write_text(FAKE_SUITE, encoding="utf-8")
    (product / "tools" / "fake_lint.py").write_text(FAKE_LINT, encoding="utf-8")
    (product / "suite.json").write_text("{}\n", encoding="utf-8")
    root = story_ready.make_project(tmp_path / "proj", product=product, story=STORY,
                                    cycle="c-1")
    set_keys(
        root,
        "commands",
        test=f"{sys.executable} tools/fake_suite.py",
        test_report="junit:build/junit.xml",
        lint=f"{sys.executable} tools/fake_lint.py",
        lint_report="sarif:build/lint.sarif",
    )
    set_keys(root, "paths", source=["src/**"], tests=["tests/**"])
    (root / "src").mkdir(exist_ok=True)
    (root / "src" / "mod.py").write_text("one = 1\ntwo = 2\n", encoding="utf-8")
    (root / "findings.json").write_text(json.dumps({
        "linty": [{"rule": "style.space", "path": "src/mod.py", "line": 1}]}),
        encoding="utf-8")
    _commit(root, "the sources and the finding")
    head = baseline_project.head_of(root)

    # the configuration's report key is what the record's take reads (P12)
    config = load(root / ".factory" / "factory.toml")
    assert config.command("lint_report") == "sarif:build/lint.sarif"

    BL.create(root, "ingest", head=head)
    taken = BL.take_job(root, "ingest", head, wait=180)
    assert taken["ok"] is True, taken.get("error")
    assert taken["parts"]["lint"]["mode"] == "ids"
    assert taken["parts"]["lint"]["count"] == 1
    baseline_ids = BL.read(root, "ingest").parts["lint"].ids

    # the finding moves 40 lines lower: the line's text is what the identity
    # hashes, so the record's list still covers it, and the part does not fail
    body = "\n" * 40 + "one = 1"
    (root / "src" / "mod.py").write_text(body + "\n", encoding="utf-8")
    (root / "findings.json").write_text(json.dumps({
        "linty": [{"rule": "style.space", "path": "src/mod.py", "line": 41}]}),
        encoding="utf-8")
    _commit(root, "the finding moves")

    now = []
    _commit(root, "settling")
    done = subprocess.run([sys.executable, "tools/fake_lint.py"], cwd=root,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    now = [one.identity for one in BL.read_sarif(root / "build" / "lint.sarif", root)]
    part = BL.Part(name="lint", mode="ids", at=head, exit=1, count=len(baseline_ids),
                   ids=baseline_ids, sample=[], reason="")
    verdict = BL.judge_findings(part, exit_code=1, now=now)
    assert verdict.failed is False and verdict.new == []

    # the same comparison through the green gate itself (the plan's seam N1:
    # "a moved inherited finding passes green")
    monkeypatch.undo()  # the survey's precondition reads the real approval
    from tests.unit import gate_project
    from tests.unit.gate_project import run_gate  # STORY: the module-level import
    from tests.unit.test_gate_green import IMPL

    record = _cycle(root)
    record["baseline"] = "ingest"
    _cycle_write(root, record)
    env = {"HOME": str(tmp_path), "VSDD_CALLER": gate_project.write_caller(root, IMPL)}
    code, out, err = story_ready.run_vsdd(root, "survey", "story", "--subject", STORY,
                                          "--json", environ=env)
    assert code == 0, (out, err)
    run = json.loads(out).get("run_id", "")
    assert run, err
    gate_project.commit_story(root, {
        "tally/blade.py": gate_project.BLADE_WITH_STUB,
        "tests/test_blade.py": gate_project.NEW_TESTS,
        "suite.json": json.dumps({"cases": [
            {"classname": "tests.test_blade.TestBlade", "name": "test_one",
             "outcome": "fail"}], "exit": 1}),
        "findings.json": json.dumps({
            "linty": [{"rule": "style.space", "path": "src/mod.py", "line": 41}]}),
    }, "the story's first commit")
    code, red, _err = run_gate(root, "gate", "red", "--story", STORY, "--run", run,
                               env=env)
    assert code == 0 and red["passed"] is True, red["failures"]
    gate_project.commit_story(root, {
        "tally/blade.py": gate_project.BLADE_FIXED,
        "suite.json": json.dumps({"cases": [
            {"classname": "tests.test_blade.TestBlade", "name": "test_one",
             "outcome": "pass"}], "exit": 0}),
        "findings.json": json.dumps({
            "linty": [{"rule": "style.space", "path": "src/mod.py", "line": 41}]}),
    }, "the fix")
    code, green, _err = run_gate(root, "gate", "green", "--story", STORY, "--run", run,
                                 env=env)
    assert code == 0 and green["passed"] is True, green["failures"]
    assert not any("new lint finding" in one for one in green["failures"])
    assert green["metrics"]["baseline"] == "ingest"


def _cycle(root):
    from vsdd.state.cycles import cycle_read

    return cycle_read(root, "c-1")


def _cycle_write(root, record):
    from vsdd.state.cycles import cycle_write

    cycle_write(root, record)


def _commit(root, message: str) -> None:
    for args in (["git", "add", "-A"], ["git", "commit", "-qm", message]):
        done = subprocess.run(args, cwd=root, capture_output=True, text=True)
        if done.returncode != 0 and "nothing to commit" not in done.stdout + done.stderr:
            raise AssertionError(f"git failed: {done.stderr}")
