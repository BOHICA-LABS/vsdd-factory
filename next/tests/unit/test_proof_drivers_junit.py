"""The JUnit-red check's tests (plan 7, ``jr``; P3REQ-02 part 4): 3.5 by
hand, over a real project's real records (plan 7: nothing hand-written
where a store writes -- the stories, closures and evidence here go through
the real stores, and ``kept/`` holds their copies, as the watch's would).
"""

from __future__ import annotations

import shutil
import subprocess
from io import StringIO
from pathlib import Path

from tests.e2e.proofs import projects as PJ
from tests.e2e.proofs.junit_red import check_fix_red_reads_junit

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import claude_stand_ins_on_path  # noqa: F401

CYCLE = "c-1"


def _init(tmp_path: Path) -> Path:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    PJ.build("brownfield", run_dir)
    project = run_dir / "project"
    from vsdd.cli import dispatch

    code = dispatch.main(["-C", str(project), "init", "--fresh"],
                         stdout=StringIO(), stderr=StringIO(), stdin_tty=True,
                         environ={"HOME": str(run_dir)})
    assert code == 0
    # the cycle the stories belong to, as the loader's recipe writes it
    from vsdd.state.cycles import cycle_write
    from vsdd.state.store import now

    cycle_write(project, {
        "id": CYCLE, "kind": "product", "title": "The proof's cycle",
        "route": "standard", "opened": now(), "baseline": "", "request": "brief",
    })
    return run_dir


def _story(project: Path, ident: str, *, kind: str, impl: str = "") -> str:
    epic = "E-9"
    rel = f".factory/stories/{epic}/{ident}.md"
    path = project / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["---", f"id: {ident}", f"title: Story {ident}", "status: done",
             f"cycle: {CYCLE}", f"kind: {kind}", "priority: P1"]
    if impl:
        lines.append(f"impl_method: {impl}")
    lines += ["---", "", f"# {ident}", "", "Works as specified.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return ident


def _flush(project: Path, message: str) -> str:
    from vsdd.state.commits import flush

    result = flush(project, message)
    assert result["state"] in ("committed", "clean", "partial"), result
    # the state the stores wrote lives on the state branch; its tip is the
    # commit the delivery's sha names here
    done = subprocess_run_git(project, "rev-parse", "--verify", "--quiet",
                              "refs/heads/factory-artifacts")
    tip = done.strip()
    return tip or subprocess_head(project)


def subprocess_run_git(project: Path, *args: str) -> str:
    import subprocess

    done = subprocess.run(["git", *args], cwd=project, capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def _tree_of(project: Path) -> str:
    done = subprocess_run_git(project, "rev-parse", "HEAD^{tree}")
    return done.strip()


def subprocess_head(project: Path) -> str:
    import subprocess

    done = subprocess.run(["git", "rev-parse", "HEAD"], cwd=project,
                          capture_output=True, text=True)
    assert done.returncode == 0
    return done.stdout.strip()


def _close_harness(project: Path, ident: str, merged: str) -> None:
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["state"] = "closed"
        record.setdefault("delivery", {})["merged_sha"] = merged

    closure_update(project, CYCLE, "story", ident, mutate)


def _red(project: Path, ident: str, sha: str, *, passed: bool = True,
         tests: list | None = None, seq_key: str = "") -> dict:
    from vsdd.state.gate_evidence import evidence_write

    record = {
        "gate": "red", "subject": ident, "sha": sha, "passed": passed,
        "tests": [f"{ident}::test_one"] if tests is None else tests,
        "frozen": [], "criteria": {},
    }
    if not passed:
        record.pop("frozen")
        record["failures"] = ["the test fails for a reason"]
    written = evidence_write(project, record)
    # the watch's copy: kept/evidence/<ident>/red.<sha12>.json, every record
    # of the subject, as the watch copies each new or changed file
    kept = project.parent / "kept" / "evidence" / ident
    kept.mkdir(parents=True, exist_ok=True)
    for source in (project / ".factory" / "local" / "evidence" / ident).glob(
            "red.*.json"):
        shutil.copyfile(source, kept / source.name)
    return written


def _world(run_dir: Path) -> Path:
    return run_dir / "project"


def test_nothing_kept_is_not_measurable(tmp_path):
    run_dir = _init(tmp_path)
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "not measurable: no evidence is kept" in result.text
    assert result.counted is True and result.group == "enforceable"


def test_a_passed_red_on_a_merged_harness_chore_passes(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    head = subprocess_head(project)
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    _close_harness(project, harness, head)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, subprocess_head(project))
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is True, result.text
    assert "1 red(s)" in result.text


def test_a_ci_chore_merged_after_the_red_still_passes(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    head = subprocess_head(project)
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    _close_harness(project, harness, head)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, subprocess_head(project))
    ci = _story(project, "S-9.04", kind="chore", impl="ci")
    _flush(project, f"add {ci}")  # a ci chore is in neither set
    assert check_fix_red_reads_junit(run_dir).ok is True


def test_a_fix_with_no_red_and_the_chors_own_red_still_pass(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    head = subprocess_head(project)
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    _close_harness(project, harness, head)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, subprocess_head(project))
    chore = _story(project, "S-9.05", kind="chore", impl="ci")
    _flush(project, f"add {chore}")
    # the chore's own red: not one of the reds the check reads
    _red(project, chore, subprocess_head(project), passed=False)
    assert check_fix_red_reads_junit(run_dir).ok is True


def test_the_newer_of_two_reds_failing(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    head = subprocess_head(project)
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    _close_harness(project, harness, head)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, subprocess_head(project), passed=True)
    # the second red is measured at a later commit of the product, so the
    # two records stand beside each other (a red names its commit's sha)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "a later commit"],
                   cwd=project, check=True)
    newer = _red(project, fix, subprocess_head(project), passed=False)
    assert newer["seq"] > 1
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "failed" in result.text


def test_a_red_without_tests_fails(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    head = _flush(project, "the product")
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    _close_harness(project, harness, head)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, subprocess_head(project), tests=[])
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "names no test" in result.text


def test_no_harness_chore_is_not_measurable(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    fix = _story(project, "S-9.03", kind="fix")
    red_at = _flush(project, f"add {fix}")
    _red(project, fix, red_at)
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "no delivered harness chore" in result.text


def test_a_harness_not_delivered_is_not_measurable(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")  # no closure: not delivered
    fix = _story(project, "S-9.03", kind="fix")
    red_at = _flush(project, f"add {fix}")
    _red(project, fix, red_at)
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "not delivered" in result.text


def test_a_red_not_ancestor_of_the_harness_merge_fails(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    orphan = subprocess_run_git(
        project, "commit-tree", _tree_of(project), "--no-gpg-sign", "-m", "elsewhere")
    import subprocess

    subprocess.run(["git", "tag", "elsewhere", orphan], cwd=project, check=True)
    _close_harness(project, harness, orphan)  # a real commit of no branch
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, subprocess_head(project))
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "not an ancestor" in result.text


def test_an_unknown_commit_is_not_measurable(tmp_path):
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    tip = _flush(project, f"add {harness}")
    _close_harness(project, harness, tip)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    _red(project, fix, "0123456789abcdef0123456789abcdef01234567")
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False
    assert "not measurable" in result.text


def test_one_red_before_the_harness_merge_fails(tmp_path):
    """A red made before the harness chore's merge: its commit does not
    descend from the harness merge, so the check fails (WR-14)."""
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    red_at = subprocess_head(project)
    _red(project, fix, red_at)
    # the harness chore merges AFTER the red: its merged sha is later
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "the merge after"],
                   cwd=project, check=True)
    _close_harness(project, harness, subprocess_head(project))
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False, result.text
    assert "not an ancestor" in result.text


def test_a_fix_story_with_no_red_is_not_measurable(tmp_path):
    """A fix story whose red never stood: nothing measurable (WR-14)."""
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    head = subprocess_head(project)
    harness = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness}")
    _close_harness(project, harness, head)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    # evidence is kept, but of a subject no story names: the fix's own red
    # never stood
    _red(project, "S-OTHER", head)
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False, result.text
    assert "no story holds a red" in result.text


def test_each_harness_must_ancestor_each_red(tmp_path):
    """Two harness chores on independent lines, and a red on each: every
    pairing must hold -- the ancestry is an `all`, never an `any` (WR-14)."""
    run_dir = _init(tmp_path)
    project = _world(run_dir)
    _flush(project, "the product")
    base = subprocess_head(project)
    harness_a = _story(project, "S-9.02", kind="chore", impl="toolchain")
    _flush(project, f"add {harness_a}")
    sha_a = subprocess_head(project)
    # harness B's merge: a sibling commit of the base, on no branch
    tree = subprocess_run_git(project, "rev-parse", f"{base}^{{tree}}")
    sha_b = subprocess_run_git(
        project, "commit-tree", tree, "-p", base, "--no-gpg-sign", "-m", "B's merge")
    _close_harness(project, harness_a, sha_a)
    # a second harness chore, delivered at B's sibling line
    harness_b = _story(project, "S-9.06", kind="chore", impl="toolchain")
    _flush(project, f"add {harness_b}")
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "b's delivery"],
                   cwd=project, check=True)
    _close_harness(project, harness_b, sha_b)
    fix = _story(project, "S-9.03", kind="fix")
    _flush(project, f"add {fix}")
    # red 1 descends from A's line; red 2 descends from B's sibling only
    _red(project, fix, subprocess_head(project))
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "a later commit"],
                   cwd=project, check=True)
    red2_parent = subprocess_run_git(project, "rev-parse", "HEAD")
    red2 = subprocess_run_git(project, "commit-tree", tree, "-p", red2_parent,
                              "--no-gpg-sign", "-m", "the second red's commit")
    _red(project, fix, red2)
    result = check_fix_red_reads_junit(run_dir)
    assert result.ok is False, result.text
    assert "not an ancestor" in result.text


def test_the_stopped_record_before_any_red_is_not_reached(tmp_path):
    """ORCH-301: a record whose state is ``stopped`` and that holds no red
    of a ``feature`` or a ``fix`` story reads ``not reached`` and is NOT
    counted; the same stopped record with a red but no delivered harness
    chore stays counted and failed, as a ``done`` run's does."""
    # stopped, nothing kept: the check was never reached
    run_dir = _init(tmp_path)
    result = check_fix_red_reads_junit(run_dir, state="stopped")
    assert result.ok is False
    assert result.counted is False, result.text
    assert result.text == "not reached: no evidence is kept", result.text
    # a done run with no red keeps the check counted and failed
    done = check_fix_red_reads_junit(run_dir, state="done")
    assert done.ok is False and done.counted is True
    assert done.text.startswith("not measurable:")
    # stopped, a red stands and no harness chore is delivered: counted, failed
    project = _world(run_dir)
    _flush(project, "the product")
    fix = _story(project, "S-9.03", kind="fix")
    red_at = _flush(project, f"add {fix}")
    _red(project, fix, red_at)
    stopped_with_red = check_fix_red_reads_junit(run_dir, state="stopped")
    assert stopped_with_red.ok is False
    assert stopped_with_red.counted is True, stopped_with_red.text
    assert "not measurable:" in stopped_with_red.text


def test_a_stopped_run_with_an_undelivered_harness_and_no_red_is_not_reached(tmp_path):
    """ORCH-301's measured case: a stopped run whose evidence is kept, whose
    harness chore is planned but not delivered, and that holds NO red of a
    ``feature`` or ``fix`` story is not counted -- 'not reached: <what>' --
    and never counted and failed on the undelivered chore."""
    (tmp_path / "stopped").mkdir(exist_ok=True)
    run_dir = _init(tmp_path / "stopped")
    project = _world(run_dir)
    _flush(project, "the product")
    _story(project, "S-9.02", kind="chore", impl="toolchain")  # planned, undelivered
    _story(project, "S-9.03", kind="fix")                      # its red never stood
    _flush(project, "add the stories")
    # evidence IS kept -- of a subject no story names, as a stopped run
    # holds before its first red
    _red(project, "S-OTHER", subprocess_head(project))
    result = check_fix_red_reads_junit(run_dir, state="stopped")
    assert result.ok is False
    assert result.counted is False, result.text
    assert result.text == "not reached: the story S-9.02 is not delivered", result.text
    # a done run of the same world keeps the check counted and failed
    done = check_fix_red_reads_junit(run_dir, state="done")
    assert done.ok is False and done.counted is True
    assert "not delivered" in done.text
