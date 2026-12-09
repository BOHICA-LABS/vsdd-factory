"""ORCH-596: the release gate's two wave rows (suite, lint) judged against
the cycle's baseline by the wave gate's own reader. Every row of the
round's table as a case through the real worker (`gate_release.work`,
``--only baseline``) on the landed sample, holding the verdict AND the
failures' text on both sides: what the record lists does not fail the row,
what is new against it still does. The rows the rulings judge as today
(a part in mode ``none``, no baseline, no record served) hold the base's
failure lines word for word.

Measured on the base c669c2943b2c927aebaf2655ae4e79d1dcf617e4 on
2026-12-05: L1 to L6 failed with ``commands.lint failed (exit 1)``; S1 to
S6 with the exit line and the failing cases; the corrupt-record case and
the hotfix case passed. The round's table counted 16 worker cases; its fix
passes added seven (XS1, XS1b, XS1c, XL1, XL2, the store-fault case, the
member case): 23 at the seal 584e20cbc. The second
round (2026-12-05, the four entries of fix-release-gate-baseline-r2 on the
sealed commit 584e20cbccdf38a997357aa8bb3d1c958bd050a9) adds ten functions
and thirteen cases: h0 to h4 (a lint the lane's signal ended), the suite's
did-not-run hold, P4, E6, the judge pin's four exits and W18; its
confirmation's pass adds O7 and O7s beside them (a lane's signal while the
report names only what the record lists). Counted on the tree of
2026-12-05: 38 worker cases here; counted on this tree, 2026-12-07, on the
base c64fe477 with the judge pin's fifth (signal) world and O7n beside
them: 40 — each holding the failures' text word for word. The shell's
status round of 2026-12-08 adds one worker case beside them (the world
whose run, not its record, ends with the shell's 137 under a tests part
in mode ids, read with SIGRTMAX absent): 41.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import release_project as rp
from tests.unit import wave_project
from tests.unit.gate_project import STORY
from vsdd.gates import baseline as bl
from vsdd.gates import gate_release as gr

LINT = '''import json, pathlib, sys
out = pathlib.Path("build"); out.mkdir(exist_ok=True)
rules = sys.argv[1:]
(out / "lint.sarif").write_text(json.dumps({"version": "2.1.0", "runs": [
    {"tool": {"driver": {"name": "lint"}}, "results": [{"ruleId": r} for r in rules]}]}))
sys.exit(1 if rules else 0)
'''

LINT_CODE = LINT.replace("rules = sys.argv[1:]",
                         "rules = sys.argv[1:-1]").replace(
    "sys.exit(1 if rules else 0)", "sys.exit(int(sys.argv[-1]))")

OLD = "def test_old_fails():\n    assert 1 == 2\n"
NEW = "def test_new_fails():\n    assert 3 == 4\n"

NOTE_NO_REPORT = ("lint failed at the baseline and has no report: "
                  "it cannot fail this gate while it exits 1 as it did at the baseline")


def _work(ns, key, **overrides):
    args = dict(cycle=ns.cycle, run=ns.run, head=ns.head, base=ns.base,
                only="baseline")
    args.update(overrides)
    ctx = wave_project.job_context(ns.root, key=key, **args)
    return gr.work(ctx)


def _lint_project(tmp_path, name, rules, report=True, exit_code=None):
    """The sample with a lint command that writes ``build/lint.sarif`` with
    the rule ids it is given and exits 1, ``lint_report`` over the report.
    ``exit_code`` pins the command's own exit whatever the rules say (the
    report still names them)."""
    ns = rp.make(tmp_path, stories=None, commands={"build": "true"}, name=name)
    script = ns.root.parent / f"{name}-lint.py"
    script.write_text(LINT if exit_code is None else LINT_CODE, encoding="utf-8")
    keys = {"lint": f"{sys.executable} {script} {' '.join(rules)}"}
    if exit_code is not None:
        keys["lint"] = f"{keys['lint']} {exit_code}"
    if report:
        keys["lint_report"] = "sarif:build/lint.sarif"
    wave_project.set_keys(ns.root, "commands", **keys)
    return ns


def _identity(tmp_path, rule):
    probe = tmp_path / f"probe-{rule}.sarif"
    probe.write_text(json.dumps({"version": "2.1.0", "runs": [
        {"tool": {"driver": {"name": "lint"}}, "results": [{"ruleId": rule}]}]}),
        encoding="utf-8")
    return bl.read_sarif(probe, tmp_path)[0].identity


def _git(root, *args):
    done = subprocess.run(["git", *args], cwd=root, capture_output=True,
                          text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _plant(root, name, text):
    (root / "tests" / name).write_text(text, encoding="utf-8")
    _git(root, "add", f"tests/{name}")
    _git(root, "commit", "-q", "-m", f"plant {name}")


def _suite_project(tmp_path, name, *, old_at_base=True, new_at_head=False):
    """The sample with a delivered story; a failing test planted before the
    story's delivery (fails at the cycle's base and at the head) or after
    (the head only)."""
    ns = wave_project.make(tmp_path, [STORY], name=name)
    ns.__class__ = rp.Release
    if old_at_base:
        _plant(ns.root, "test_old.py", OLD)
    base = _git(ns.root, "rev-parse", "HEAD")
    wave_project.deliver(ns, STORY, {})
    if new_at_head:
        _plant(ns.root, "test_new.py", NEW)
    wave_project.set_keys(ns.root, "commands", build="true", lint="true")
    ns.base, ns.head = base, _git(ns.root, "rev-parse", "HEAD")
    # the story's delivery base is the planted head: the command's own base
    # read (delivery.base) is the commit the record was taken at, so the
    # worker's base and the command's agree
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, ns.cycle, "story", STORY,
                   lambda r: r.setdefault("delivery", {}).update(base=base))
    from vsdd.state import worktrees

    worktrees.set_integration(ns.root, ns.head)
    return ns


def _failing(ns):
    """The identities that fail at the head, read off a report the sample's
    runner wrote in the root."""
    from vsdd.gates.gate_wave import read_report

    subprocess.run([sys.executable, "tools/junit_runner.py"], cwd=ns.root,
                   capture_output=True)
    cases = read_report(ns.root / "build" / "junit.xml")
    ids = [one.identity for one in cases.values() if one.failed or one.harness_error]
    import shutil

    shutil.rmtree(ns.root / "build", ignore_errors=True)
    return ids


def _red_record(ns, tests):
    """The story's red record, at the story branch's head — the sha the red
    lookup reads the record at."""
    from vsdd.state import worktrees
    from vsdd.state.gate_evidence import evidence_write

    sha = _git(worktrees.story_path(ns.root, STORY), "rev-parse", "HEAD")
    evidence_write(ns.root, {
        "gate": "red",
        "subject": STORY,
        "sha": sha,
        "passed": True,
        "frozen": [],
        "tests": list(tests),
        "criteria": {},
    })


def _exit_part(ns, part: str, exit_code: int) -> None:
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, "_standing", "ingest", "",
                   lambda r: r["baseline"]["parts"][part].update(exit=exit_code))


def _titles(out):
    return [one.get("title", "") for one in out.get("findings", [])]


def _row_metrics(ns, *, key="metricso000baseline", repo="", cycle=None,
                 head=None, base=None):
    """The baseline phase's row outcomes in process, through the gate's own
    scope, priming and phase: the one home the worker's result reduces to
    ``passed``/``failed`` strings."""
    from vsdd.config import load

    root = Path(ns.root)
    cycle = cycle or ns.cycle
    base = base or ns.base
    head = head or ns.head
    config = load(root / ".factory" / "factory.toml")
    ctx = wave_project.job_context(root, key=key, cycle=cycle, run="metrics",
                                   head=head, base=base, only="baseline")
    stories = gr._delivered_units(root, cycle, repo=repo)
    scope = gr._scope(root, config, cycle, base, head, stories, repo=repo)
    scope.key = ctx.key
    gr._prime_cycle_baseline(ctx, scope)
    answer = gr._phase(ctx, scope, gr._table(""), "baseline", None)
    return answer.metrics["checks"]


# -------------------------------------------------------------------------
# The pins that keep the change narrow.


def test_wave_rows_are_the_wave_gate_own():
    """ROWS is not changed: the two wave rows' targets are the wave gate's
    own, never retyped (test_gate_release_rows::test_table's pin, read here
    for the rows the baseline reaches)."""
    wave_targets = dict(__import__("vsdd.gates.gate_wave",
                                   fromlist=["CHECKS"]).CHECKS)
    targets = {name: target for _c, name, target in gr.ROWS}
    for name in ("suite", "lint"):
        assert targets[name] == wave_targets[name]


def test_prime_baseline_public_name():
    """The one public name of the wave gate this round adds: the reader
    itself, in the file's block of public names."""
    from vsdd.gates import gate_wave

    assert gate_wave.prime_baseline is gate_wave._prime_baseline
    assert "prime_baseline" in gate_wave.__all__


def test_page_sentence():
    """The record page of the command says the judgement in one sentence,
    read through the design's single reader, and the exit-line clauses of
    the second round (fix-release-gate-baseline-C2-2) stand beside it —
    since co-final-product-249 (W1, way (a)) as the wave gate's own rule,
    the one rule both gates' pages say."""
    from tests.design import design_path

    page = " ".join(Path(design_path("commands/gate-release.md"))
                    .read_text(encoding="utf-8").split())
    wave = " ".join(Path(design_path("commands/gate-wave.md"))
                    .read_text(encoding="utf-8").split())
    assert ("judged against the cycle's baseline by the wave gate's own "
            "reader ([[command:gate-wave]])") in page
    assert "a part no take has measured is judged without the baseline" in page
    assert ("a served record that cannot be applied fails the suite row loud "
            "and leaves the lint row judged as without the baseline") in page
    assert ("The wave gate's judge keeps the command's own exit line where "
            "nothing in the command's report accounts for its non-zero exit "
            "(the suite's report names no failed case, the lint part is in "
            "mode ids and its report names no finding, or the part's run "
            "ended by a signal — a negative status, which a runner answers "
            "where it exec'd its program, or the shell's own 128 plus the "
            "signal's number, 129 up to 128 + the system's highest signal "
            "number, where the lane's shell did not, the reading's limits as "
            "the wave gate's page states them — the suite's part in a mode "
            "other than exit, the lint part in mode ids), as without the "
            "baseline") in page
    assert ("a lint part in mode exit that ran is judged by the wave gate's "
            "judge alone") in page
    assert "a lint that did not run fails the row with its own line" in page
    assert ("a part that failed at the baseline and has no report excuses "
            "the suite's exit only while the command exits with the status "
            "the record holds") in page
    assert ("a lint part in mode ids whose report cannot be read does not "
            "pass") in page
    assert ("The release gate adds no rule of its own to the judge's "
            "answer") in page
    assert ("for `baseline` the served baseline record's line — its name, "
            "every part's mode, exit and digest from the summary (the "
            "record's parts the check's rows read among them), and the "
            "digest of the cycle's own red tests") in page
    assert ("Under a baseline the suite and lint rows keep the command's "
            "own exit line where nothing in the command's report accounts "
            "for a non-zero exit") in wave
    assert ("the suite's report names no failed case, the lint part is in "
            "mode ids and its report names no finding, or the part's run "
            "ended by a signal — a negative status, which a runner answers "
            "where it exec'd its program, or the shell's own 128 plus the "
            "signal's number, 129 up to 128 + the system's highest signal "
            "number read at the judging, where the lane's shell did not: a "
            "program that truly exits with such a status reads as a signal, "
            "a kill behind `make` or a wrapper that answers its own status "
            "stays unseen, and what the shell of another system hands was "
            "not measured (macOS's /bin/sh is bash and may exec a lone "
            "simple command) — the suite's part in a mode other than "
            "exit, the lint part in mode ids") in wave
    assert ("a lint that did not run fails the lint row with its own line, "
            "`lint did not run`") in wave


# -------------------------------------------------------------------------
# The lint row (L1 to L6).


def test_l1_inherited_lint_finding_passes(tmp_path):
    """L1: the part in mode ids, the one finding the command reports is
    listed, the command exits 1 — the row passes (the entry). No finding for
    the row rides in the result (the verify loop cuts no fix story)."""
    ns = _lint_project(tmp_path, "l1", ["OLD1"])
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00001work000")
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []
    assert _titles(out) == []


def test_l2_new_lint_finding_fails(tmp_path):
    """L2: the same record; the command reports the listed finding and one
    more — the row fails in the baseline's sentence, and the row's finding
    rides (the verify loop's own side)."""
    ns = _lint_project(tmp_path, "l2", ["OLD1", "NEW1"])
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00002work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint fails on what the baseline does not list: 1 new finding(s)"]
    assert "lint failed on the integration head" in _titles(out)


def test_l3_no_baseline_as_today(tmp_path):
    """L3: no baseline — the row is judged as today, word for word."""
    ns = _lint_project(tmp_path, "l3", ["OLD1"])
    out = _work(ns, "job00003work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.lint failed (exit 1)"]


def test_l4_part_none_as_today(tmp_path):
    """L4: a baseline whose lint part is in mode none — no take has measured
    it — the row is judged as today, word for word."""
    ns = _lint_project(tmp_path, "l4", ["OLD1"])
    rp.baseline_with(ns, "ingest", parts={})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00004work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.lint failed (exit 1)"]


def test_l5_exit_zero_at_base_fails_now(tmp_path):
    """L5: the part in mode exit, exit 0 at the baseline; the command exits 1
    now — a part that passed at the baseline and fails now fails the row."""
    ns = _lint_project(tmp_path, "l5", ["OLD1"], report=False)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00005work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint fails and the baseline does not excuse it: "
                               "commands.lint failed (exit 1)"]


def test_l6_exit_one_at_base_passes(tmp_path):
    """L6: the part in mode exit, exit 1 at the baseline; the command exits 1
    now — excused, with the baseline's note in the row's metrics. WHAT THE
    GATE NOW LETS PASS, named in the round's return."""
    ns = _lint_project(tmp_path, "l6", ["OLD1"], report=False)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    _exit_part(ns, "lint", 1)
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00006work000")
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []
    metrics = _row_metrics(ns, key="metricsol0000006")
    assert metrics["lint"]["baseline"] == "applied"
    assert metrics["lint"]["baseline_note"] == NOTE_NO_REPORT


# -------------------------------------------------------------------------
# The suite row (S1 to S5).


def test_s1_inherited_failing_test_passes(tmp_path):
    """S1: the part in mode ids; one test fails at the cycle's base and at
    the head and the record lists it — the row passes. No finding rides."""
    ns = _suite_project(tmp_path, "s1")
    ids = _failing(ns)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "ids", "items": list(ids)}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00007work000")
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []
    assert _titles(out) == []


def test_s2_new_failing_test_fails(tmp_path):
    """S2: the same, and a second test that fails at the head only that no
    red record of the cycle names — the row fails in the baseline's
    sentence, and the suite's finding rides."""
    ns = _suite_project(tmp_path, "s2", new_at_head=True)
    ids = _failing(ns)
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": [i for i in ids if "old" in i]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00008work000")
    assert out["passed"] is False
    assert out["failures"] == ["the suite fails on what the baseline does not list: 1 new"]
    assert "suite failed on the integration head" in _titles(out)


def test_s3_part_none_base_failure_fails(tmp_path):
    """S3: a baseline whose tests part is in mode none; one test fails at
    the base and at the head — judged as today, word for word."""
    ns = _suite_project(tmp_path, "s3")
    rp.baseline_with(ns, "ingest", parts={})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00009work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)",
                               "failed: tests.test_old::test_old_fails"]


def test_s3b_part_none_new_failure_fails(tmp_path):
    """S3b: a baseline whose tests part is in mode none; one test fails at
    the head only — a new failure in no red record — judged as today, word
    for word (R1: the wave gate's judgement of an unmeasured tests part is
    not brought to the release gate)."""
    ns = _suite_project(tmp_path, "s3b", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00010work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)",
                               "failed: tests.test_new::test_new_fails"]


def test_s4_exit_one_at_base_passes(tmp_path):
    """S4: the tests part in mode exit, exit 1 at the baseline; one test
    fails at the head only, in no red record of the cycle — excused. WHAT
    THE GATE NOW LETS PASS, named in the round's return."""
    ns = _suite_project(tmp_path, "s4", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00011work000")
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []


def test_s4_own_red_record_still_fails(tmp_path):
    """S4's other side: the failing test in a delivered story's red record
    is a cycle's own test — the row still fails (the ruling's hold)."""
    ns = _suite_project(tmp_path, "s4o", old_at_base=False, new_at_head=True)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    _red_record(ns, [one for one in _failing(ns) if "new" in one])
    out = _work(ns, "job00012work000")
    assert out["passed"] is False
    assert out["failures"] == ["the suite fails on what the baseline does not list: 1 new"]


def test_s5_no_baseline_as_today(tmp_path):
    """S5: no baseline — the suite row is judged as today, word for word."""
    ns = _suite_project(tmp_path, "s5")
    out = _work(ns, "job00013work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)",
                               "failed: tests.test_old::test_old_fails"]


# -------------------------------------------------------------------------
# The registry's answers (S6, S7, the served record that cannot be applied).


def test_s6_no_record_strict_with_metrics(tmp_path):
    """S6: the cycle names the baseline ingest and no record stands — the
    rows are judged as today, word for word, and the row's metrics say why
    (`baseline` not applied, `baseline_error` the registry's sentence)."""
    ns = _suite_project(tmp_path, "s6")
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00014work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)",
                               "failed: tests.test_old::test_old_fails"]
    metrics = _row_metrics(ns, key="metricsos0000006")
    assert metrics["suite"]["baseline"] == "not applied"
    assert (metrics["suite"]["baseline_error"]
            == "the cycle names ingest, and no record is there")


def test_s7_hotfix_without_record_passes(tmp_path):
    """S7: a hotfix cycle opened with baseline="v1.0.0", no release record
    standing, everything green — the rows pass as on the base, the metrics
    carrying `baseline_error` (the landed
    test_survey_build__gate_release::test_hotfix_cycle_delivery_target
    stays unedited and green)."""
    from vsdd.config import load
    from vsdd.state import cycles, requests as _requests, worktrees

    ns = rp.make(tmp_path, stories=None,
                 commands={"build": "true", "lint": "true"}, name="s7")
    _git(ns.root, "tag", "v1.0.0")
    queued = _requests.request_new(ns.root, title="The critical fix",
                                   body="The fix the hotfix carries.")
    cyc = cycles.cycle_open(ns.root, kind="hotfix", title="The hotfix",
                            request=queued["id"], id="hotfix-1.0.1",
                            baseline="v1.0.0")
    config = load(ns.root / ".factory" / "factory.toml")
    branch, head = gr._target(ns.root, config, cyc)
    lines = _git(ns.root, "ls-tree", "-r", branch).splitlines()
    payload = {one.split("\t")[1]: one.split("\t")[0].split()[2] for one in lines}
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=ns.root,
                          input="x = 1\n", capture_output=True,
                          text=True).stdout.strip()
    payload["hotfix-fix.py"] = blob
    index_path = ns.root / ".factory" / "local" / "tmp" / "mktree.index"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    import os

    env = dict(os.environ, GIT_INDEX_FILE=str(index_path))

    def run(*args):
        done = subprocess.run(list(args), cwd=ns.root, env=env,
                              capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout.strip()

    run("git", "read-tree", "--empty")
    for name, sha in sorted(payload.items()):
        run("git", "update-index", "--add", "--cacheinfo", f"100644,{sha},{name}")
    tree = run("git", "write-tree")
    commit = _git(ns.root, "commit-tree", tree, "-p", branch, "-m", "the hotfix fix")
    _git(ns.root, "update-ref", f"refs/heads/{branch}", commit)
    worktrees.set_integration(ns.root, commit)
    base = gr._base_of(ns.root, cyc["id"], commit)
    out = _work(ns, "job00015work000", cycle=cyc["id"], head=commit, base=base)
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []
    metrics = _row_metrics(ns, key="metricsos0000007", cycle=cyc["id"],
                           head=commit, base=base)
    assert metrics["suite"]["baseline"] == "not applied"
    assert (metrics["suite"]["baseline_error"]
            == "the cycle names release, and no record is there")
    assert metrics["lint"]["baseline_error"] == metrics["suite"]["baseline_error"]


def test_served_corrupt_record_fails_loud(tmp_path):
    """A record that is served and cannot be applied is the wave gate's
    judge's to answer, loud — never read as 'no baseline' and never a pass:
    rows that pass on a project without the gate's read fail with the wave
    gate's line. WHAT PASSED ON THE BASE AND FAILS ON THE MARK, named in the
    round's return."""
    ns = _lint_project(tmp_path, "cor", ["OLD1"], report=False)
    wave_project.set_keys(ns.root, "commands", lint="true")
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    from vsdd.state.cycles import closure_update

    closure_update(ns.root, "_standing", "ingest", "",
                   lambda r: r["baseline"]["parts"]["lint"].update(digest="0" * 64))
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00016work000")
    assert out["passed"] is False
    assert any(one.startswith("the baseline could not be applied: ")
               for one in out["failures"]), out["failures"]


# -------------------------------------------------------------------------
# The exit line the record's own sentences do not account for (the round's
# second measure, XS1, XS1b, XS1c, XL1): once the baseline is applied a
# command's nonzero exit is no failure of the row by itself — but when
# nothing in its report accounts for it, the base's own line stands.


def _advance(ns):
    """The head moves: the integration tree follows, as a delivery would."""
    from vsdd.state import worktrees

    ns.head = _git(ns.root, "rev-parse", "HEAD")
    worktrees.set_integration(ns.root, ns.head)


def _force_suite_exit(ns, code: int) -> None:
    """The suite command runs the runner and exits ``code`` whatever the
    cases said — the ordinary shape of a coverage floor under the mark, or
    of pytest's no-tests-collected exit 5."""
    wave_project.set_keys(
        ns.root, "commands",
        test=f"{sys.executable} tools/junit_runner.py; exit {code}")


def _head_fixes_the_old_failure(tmp_path, name):
    ns = _suite_project(tmp_path, name)
    ids = _failing(ns)
    _force_suite_exit(ns, 1)
    (ns.root / "tests" / "test_old.py").unlink()
    _git(ns.root, "add", "tests/test_old.py")
    _git(ns.root, "commit", "-q", "-m", "the head fixes the old failure")
    _advance(ns)
    return ns, ids


def test_xs1_record_lists_a_failure_the_head_has_fixed(tmp_path):
    """XS1: the tests part in mode ids lists the base's old failure, which
    the head has fixed; every JUnit case passes and the command exits 1 —
    the row fails on the mark with exactly the base's one line."""
    ns, ids = _head_fixes_the_old_failure(tmp_path, "xs1")
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": list(ids)}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00017work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)"]


def test_xs1b_empty_ids_same_line(tmp_path):
    """XS1b: the same with an ids list that is empty — the exit line stands."""
    ns, _ids = _head_fixes_the_old_failure(tmp_path, "xs1b")
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": []}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00018work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)"]


def test_xs1c_exit_zero_at_base_all_cases_pass(tmp_path):
    """XS1c: the tests part in mode exit with exit 0 at the baseline, every
    case passes and the command exits 1 — a part that passed at the baseline
    and fails now fails the row (R3), with the base's own line."""
    ns, _ids = _head_fixes_the_old_failure(tmp_path, "xs1c")
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00019work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 1)"]


def test_xl1_empty_sarif_with_nonzero_exit(tmp_path):
    """XL1: the lint part in mode ids, and the command exits 1 with a SARIF
    that lists nothing — the row fails on the mark with exactly the base's
    one line."""
    ns = _lint_project(tmp_path, "xl1", [], exit_code=1)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "ids", "items": []}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00020work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.lint failed (exit 1)"]


def test_xl2_report_gone_exit_zero_fails_on_the_mark(tmp_path):
    """XL2 (C1-4's departure, named, no product change): the lint part in
    mode ids, ``commands.lint_report`` over ``build/lint.sarif``, and the
    lint command exits 0 and writes no report — the base passes and the
    mark fails strictly: without a readable report the record's items
    cannot be compared."""
    ns = _lint_project(tmp_path, "xl2", ["OLD1"])
    wave_project.set_keys(ns.root, "commands", lint="true")
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00021work000")
    assert out["passed"] is False
    assert out["failures"] == [
        "lint fails and the baseline does not excuse it: "
        "no readable lint report now"]


def test_storecorrupt_in_the_standing_record_answers_loud(tmp_path):
    """C1-1: a standing record whose closure does not parse is not the
    worker's crash and not 'no baseline' (R4: the wave gate's judge answers,
    loud): the worker answers passed False, its failures naming the
    application's fault."""
    ns = _lint_project(tmp_path, "c11", ["OLD1"], report=False)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    rp.set_cycle_baseline(ns, "ingest")
    record_file = (ns.root / ".factory" / "cycles" / "_standing" / "units"
                   / "ingest.json")
    assert record_file.is_file(), "the standing record's own file moved"
    record_file.write_text("{ not json", encoding="utf-8")
    out = _work(ns, "job00022work000")
    assert out["passed"] is False
    assert any(one.startswith("the baseline could not be applied: ")
               for one in out["failures"]), out["failures"]


def test_member_served_record_drives_the_lint_row(tmp_path):
    """C1-2: the member branch of the registry's read — at a hub member the
    record is read with the member's repo, and the member's ingest record
    drives the lint row: the row the command's own exit fails passes on the
    record the member holds. Through the real command line, ``vsdd gate
    release --repo api --only baseline``."""
    import json as json_mod

    from tests.unit.hub_project import SESSION, admitted_story, caller, make_hub, vsdd
    from vsdd.gates import baseline as BL
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import STANDING, closure_update, cycle_read, cycle_write

    hub = make_hub(tmp_path)
    key = caller(hub)
    sarif = json_mod.dumps({"version": "2.1.0", "runs": [
        {"tool": {"driver": {"name": "lint"}},
         "results": [{"ruleId": "OLD1"}]}]})
    for key_, value in (
            ("commands.lint", "mkdir -p build && printf '%s' '" + sarif
             + "' > build/lint.sarif && exit 1"),
            ("commands.lint_report", "sarif:build/lint.sarif")):
        code, out, err = vsdd(hub, "config", "set", key_, value, tmp=tmp_path)
        assert code == 0, (out, err)
    # the member's ingest record stands before the admit (the landed member
    # test's ordering), its lint part listing the member's one inherited
    # finding, in the identities the record's own pages hold
    member_head = _git(hub / "repos/api", "rev-parse", "HEAD")
    BL.create(hub, "ingest", head=member_head, release_tag="", repo="api")
    items = sorted([BL.ident(_identity(tmp_path, "OLD1"))])
    pages = BL._write_pages(hub, "ingest", "lint", items, repo="api")

    def hold_lint(record) -> None:
        row = record["baseline"]["parts"].setdefault("lint", {})
        row.update({"mode": "ids", "count": len(items), "pages": pages,
                    "digest": BL.digest_of(items), "sample": items[:5]})
        row.setdefault("at", "")
        row.setdefault("exit", 0)
        row.setdefault("reason", "")

    closure_update(hub, STANDING, "ingest", "api", hold_lint)
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    record = cycle_read(hub, "c-1")
    record["baseline"] = "ingest"
    cycle_write(hub, record)
    closure_update(hub, "c-1", "story", "S-1.01",
                   lambda r: r.setdefault("delivery", {}).update(
                       merged_sha=member_head))
    # the story run's hold on the member's scope released, as the landed
    # member test does, so the verify run can take the scope
    code, out, err = vsdd(hub, "lock", "release", "--json", key=key,
                          tmp=tmp_path)
    assert code in (0, 1), (out, err)
    verify_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="verify",
        subject="", session=SESSION, cycle="c-1", repository="api",
        stories=["S-1.01"],
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "release", "--run", verify_run,
                          "--repo", "api", "--only", "baseline", "--wait",
                          "180", "--json", key=key, tmp=tmp_path)
    assert code == 0, (out, err)
    answer = json_mod.loads(out)
    assert answer.get("passed") is True, answer.get("failures")
    assert not [one for one in answer.get("failures", []) if "lint" in one]


# -------------------------------------------------------------------------
# The second round (fix-release-gate-baseline-r2): the lint that did not run
# (ORCH-596's open part), the suite's excuse held at the record's own status
# (ORCH-682, with P4 its other side), the lint row pinned to the wave gate's
# judge, and W18's named strictness. A lint whose lane ended by signal: the
# command ends with `exec <python> <hup.py>`, whose script resets SIGHUP to
# SIG_DFL and kills itself with it, so the lane records code -1 whatever the
# caller inherited.


HUP = ("import os, signal\n"
       "signal.signal(signal.SIGHUP, signal.SIG_DFL)\n"
       "os.kill(os.getpid(), signal.SIGHUP)\n")


def _hup_script(tmp_path, name):
    path = Path(tmp_path) / f"{name}-hup.py"
    path.write_text(HUP, encoding="utf-8")
    return path


TERM = ("import os, signal\n"
        "signal.signal(signal.SIGTERM, signal.SIG_DFL)\n"
        "os.kill(os.getpid(), signal.SIGTERM)\n")


def _term_script(tmp_path, name):
    """The HUP helper's SIGTERM form (the confirmation's O7, O7s): the
    script resets SIGTERM to SIG_DFL and kills itself with it, so the lane
    records the signal as a negative code other than the did-not-run
    sentinel (-15, not -1)."""
    path = Path(tmp_path) / f"{name}-term.py"
    path.write_text(TERM, encoding="utf-8")
    return path


def _lint_world(tmp_path, name, rules, tail, *, report):
    """The lint sample whose command writes the SARIF its rules name and
    then runs ``tail`` as shell text (the report written before the tail
    ends the lane)."""
    ns = rp.make(tmp_path, stories=None, commands={"build": "true"}, name=name)
    script = ns.root.parent / f"{name}-lint.py"
    script.write_text(LINT, encoding="utf-8")
    keys = {"lint": f"{sys.executable} {script} {' '.join(rules)}; {tail}"}
    if report:
        keys["lint_report"] = "sarif:build/lint.sarif"
    wave_project.set_keys(ns.root, "commands", **keys)
    return ns


def test_h0_control_no_baseline_did_not_run(tmp_path):
    """h0, the control: no baseline — the row is judged as today, word for
    word, on the base, on the sealed commit and here alike."""
    hup = _hup_script(tmp_path, "h0")
    ns = _lint_world(tmp_path, "h0", ["OLD1"], f"exec {sys.executable} {hup}",
                     report=False)
    out = _work(ns, "job00023work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint did not run"]


def test_h1_signal_ids_empty(tmp_path):
    """h1 (ORCH-596's open part): the lint part in mode ids with an empty
    list, an empty SARIF, the lint process ended by the signal — the row
    fails on the mark with exactly the base's own line. RED FIRST: on the
    sealed commit the mark passes."""
    hup = _hup_script(tmp_path, "h1")
    ns = _lint_world(tmp_path, "h1", [], f"exec {sys.executable} {hup}",
                     report=True)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "ids", "items": []}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00024work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint did not run"]


def test_h2_signal_ids_listing(tmp_path):
    """h2: the lint part in mode ids listing OLD1, the SARIF names OLD1, the
    lint process ended by the signal — the base's own line. RED FIRST: on
    the sealed commit the mark passes."""
    hup = _hup_script(tmp_path, "h2")
    ns = _lint_world(tmp_path, "h2", ["OLD1"], f"exec {sys.executable} {hup}",
                     report=True)
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00025work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint did not run"]


def test_h3_signal_exit_one_at_base(tmp_path):
    """h3: the lint part in mode exit with exit 1 at the baseline, the lint
    process ended by the signal — the base's own line. RED FIRST: on the
    sealed commit the mark passes."""
    hup = _hup_script(tmp_path, "h3")
    ns = _lint_world(tmp_path, "h3", ["OLD1"], f"exec {sys.executable} {hup}",
                     report=False)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    _exit_part(ns, "lint", 1)
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00026work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint did not run"]


def test_h4_signal_exit_zero_at_base(tmp_path):
    """h4: the lint part in mode exit with exit 0 at the baseline, the lint
    process ended by the signal — the base's own line, and not the judge's
    sentence about a comparison: a check that did not run compared nothing.
    RED FIRST: on the sealed commit the mark fails with the judge's sentence
    about a comparison, then 'lint fails on what the baseline does not
    list: 0 new, True failed', the words ORCH-1918's round replaced with
    'lint fails and the baseline does not excuse it: commands.lint did not
    run'."""
    hup = _hup_script(tmp_path, "h4")
    ns = _lint_world(tmp_path, "h4", [], f"exec {sys.executable} {hup}",
                     report=False)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00027work000")
    assert out["passed"] is False
    assert out["failures"] == ["lint did not run"]


def test_suite_lane_signalled_reads_did_not_run(tmp_path):
    """The suite's hold, once (ORCH-596): under a served record in mode ids
    the suite's lane ends the way the lint's does — the wave judge answers
    'suite did not run' before it reads the baseline, on the base and on
    the tree alike, word for word; no line of this round judges it."""
    hup = _hup_script(tmp_path, "hs")
    ns = _suite_project(tmp_path, "hs", old_at_base=False)
    wave_project.set_keys(
        ns.root, "commands",
        test=f"{sys.executable} tools/junit_runner.py; "
             f"exec {sys.executable} {hup}")
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "ids", "items": []}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00028work000")
    assert out["passed"] is False
    assert out["failures"] == ["suite did not run"]


def test_p4_exit_one_at_base_no_failed_case_passes(tmp_path):
    """P4 (fix-release-gate-baseline-C2-1): the tests part in mode exit with
    exit 1 at the baseline, every case passes, the command exits 1 — R3's
    excuse at the record's own status, S4's kind, named beside S4 as what
    the gate lets pass under R3. The row's metrics carry the judge's note."""
    ns = _suite_project(tmp_path, "p4", old_at_base=False)
    _force_suite_exit(ns, 1)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00029work000")
    assert out["passed"] is True, out["failures"]
    assert out["failures"] == []
    metrics = _row_metrics(ns, key="metricsop0000004")
    assert metrics["suite"]["baseline"] == "applied"
    assert metrics["suite"]["baseline_note"] == (
        "tests failed at the baseline and has no report: it cannot fail this gate "
        "while it exits 1 as it did at the baseline")


def test_e6_exit_two_at_the_record_of_one_fails(tmp_path):
    """E6 (ORCH-682's own branch): the tests part in mode exit with exit 1
    at the baseline, every case passes, and the command exits 2 — another
    status than the record holds: the excuse does not reach it and the row
    fails with exactly the base's own line. RED FIRST: on the sealed commit
    the mark passes."""
    ns = _suite_project(tmp_path, "e6", old_at_base=False)
    _force_suite_exit(ns, 2)
    rp.baseline_with(ns, "ingest", parts={"tests": {"mode": "exit"}})
    _exit_part(ns, "tests", 1)
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00030work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit 2)"]


_PIN_JOBS = {1: "job00031work000", 3: "job00032work000",
             127: "job00033work000", 126: "job00034work000",
             -15: "job00038work000"}

_TERM_TAIL = "EXEC-TERM-SENTINEL"


@pytest.mark.parametrize("code,tail", [
    (1, "exit 1"),
    (3, "exit 3"),
    (127, "eq-no-such-lint-tool"),
    (126, "./nonexec.sh"),
    (-15, _TERM_TAIL),
], ids=["one", "three", "cannot-start", "not-executable", "signal"])
def test_lint_row_answers_as_the_wave_judge(tmp_path, code, tail):
    """The lint row pinned to the wave gate's judge (ORCH-682's second
    part): on a lint part in mode exit with 1 at the baseline and no report
    key, the worker's ``passed`` equals ``not bl.judge_findings(part,
    exit_code=<the head's exit>, now=None).failed`` — the judge called by
    its public name, the part positional and ``exit_code`` and ``now``
    keyword, as gate_wave's lint baseline calls it. On the unit's own tree
    all four worlds passed on both sides of the equation; above
    fix-baseline-exit, where the unit is joined, the three worlds at another
    status than the record's fail on both sides, and there a second rule on
    the status cannot be told from the judge's own. The break
    a-second-lint-rule therefore adds a second definition where the judge
    passes, at the record's own status: this case turns red on the exit-1
    world. The fifth world (the 'signal' one, code -15, the rider of
    fix-release-gate-baseline-r2-C2-2) ends the lint's lane by SIGTERM
    through the TERM helper: the worker and the judge answer that world
    alike on every tree it is read on. It does not guard the break
    signal-rule-reaches-mode-exit: on this tree the wave judge refuses a
    mode-exit part at a signal, so that world answers False on both sides
    of the pin and passes under that break — the guard of the rule's mode
    condition is test_signal_rule_reaches_mode_ids_only in
    test_co_final_product_236_round.py."""
    if tail == _TERM_TAIL:
        tail = f"exec {sys.executable} {_term_script(tmp_path, 'eq-term')}"
    ns = _lint_world(tmp_path, f"eq{code}", [], tail, report=False)
    if tail == "./nonexec.sh":
        (ns.root / "nonexec.sh").write_text("#!/bin/sh\nexit 0\n",
                                            encoding="utf-8")
        _git(ns.root, "add", "nonexec.sh")
        _git(ns.root, "commit", "-q", "-m", "the tool that cannot run")
        _advance(ns)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "exit"}})
    _exit_part(ns, "lint", 1)
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, _PIN_JOBS[code])
    record = bl.load(Path(ns.root), ns.cycle)
    judged = not bl.judge_findings(record.parts["lint"], exit_code=code,
                                   now=None).failed
    assert out["passed"] is judged


def test_w18_no_report_key_mode_ids_exit_zero_fails(tmp_path):
    """W18 (the named strictness of S5, beside C1-4's XL2): a lint part in
    mode ids with an empty list on a project with NO commands.lint_report,
    the lint command exiting 0 — a check that cannot measure does not pass:
    the judge's own sentence. It passes on the base; no product line of
    this round holds it."""
    ns = _lint_world(tmp_path, "w18", [], "exit 0", report=False)
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "ids", "items": []}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00035work000")
    assert out["passed"] is False
    assert out["failures"] == [
        "lint fails and the baseline does not excuse it: "
        "no readable lint report now"]


def test_o7_signal_ids_listing_term_fails(tmp_path):
    """O7 (the confirmation's C1-2, its ruling (b)): the lint part in mode
    ids listing OLD1, the SARIF names OLD1, the lint process ended by
    SIGTERM — a signal is no exit status a report can name, so the report
    accounts for the command's ending by nothing and the base's own line
    returns. R2's indifference to the exit in mode ids holds for the
    statuses a report can carry (W12, W13). RED FIRST: on the tree before
    this pass the mark passes; the h2 world reads -1, the did-not-run
    sentinel, and keeps its 'lint did not run'."""
    term = _term_script(tmp_path, "o7")
    ns = _lint_world(tmp_path, "o7", ["OLD1"], f"exec {sys.executable} {term}",
                     report=True)
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00036work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.lint failed (exit -15)"]


def test_o7s_signal_tests_ids_listed_failing_fails(tmp_path):
    """O7s (the confirmation's C1-2, its ruling (b)): the tests part in
    mode ids whose report names the inherited failing case still failing,
    the lane ended by SIGTERM — the base's own line, not the judge's
    silence. RED FIRST: on the tree before this pass the mark passes; on
    the base the row failed with the exit line and the failing case, and
    this round's rule answers the exit line."""
    term = _term_script(tmp_path, "o7s")
    ns = _suite_project(tmp_path, "o7s")
    wave_project.set_keys(
        ns.root, "commands",
        test=f"{sys.executable} tools/junit_runner.py; "
             f"exec {sys.executable} {term}")
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": list(_failing(ns))}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00037work000")
    assert out["passed"] is False
    assert out["failures"] == ["commands.test failed (exit -15)"]


def test_o7n_signal_ids_new_finding_keeps_judge_line(tmp_path):
    """O7n (fix-release-gate-baseline-r2-C2-1, its (a)): the lint part in
    mode ids listing OLD1, the SARIF names OLD1 and NEW1, the lane ended by
    SIGTERM — the wave gate's judge has already failed the row (one new
    finding), and the row keeps the JUDGE's line: the exit-line rule
    restores nothing where the judge has failed, as the record page's clause
    now reads it (the page is rewritten in the code's own order)."""
    term = _term_script(tmp_path, "o7n")
    ns = _lint_world(tmp_path, "o7n", ["OLD1", "NEW1"],
                     f"exec {sys.executable} {term}", report=True)
    rp.baseline_with(ns, "ingest", parts={
        "lint": {"mode": "ids", "items": [_identity(tmp_path, "OLD1")]}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _work(ns, "job00039work000")
    assert out["passed"] is False
    assert out["failures"] == [
        "lint fails on what the baseline does not list: 1 new finding(s)"]


# -------------------------------------------------------------------------
# The wave gate's own cells (the round of co-final-product-249, W1 way (a)):
# the exit-line rule stands in the wave gate's two judges, so the WAVE gate's
# answer moves where the record's sentences account for a command's nonzero
# exit by nothing — the cells the finding named, XS1 and XL1, through the
# wave gate's real worker.


def _wave_work(ns, key):
    """The wave gate's worker in process, the wave's schedule stood in (the
    landed cross test's shape, tests/cross/test_baseline__gate_wave): the
    sample holds no scenario artifacts, so the schedule answers an empty
    wave while the suite and lint rows are judged by the worker's own
    judges."""
    import time
    import types

    from vsdd.config import load
    from vsdd.gates import gate_wave
    from vsdd.gates.jobs import JobContext

    log = ns.root / ".factory" / "local" / "jobs" / f"{key}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.touch()
    ctx = JobContext(
        root=ns.root, key=key,
        args={"wave": ns.wave, "cycle": ns.cycle, "run": ns.run,
              "head": ns.head, "base": ns.base, "branch": "develop",
              "moved": []},
        config=load(ns.root / ".factory" / "factory.toml"),
        log=log, deadline=time.monotonic() + 3600.0, guard={"pgid": None},
        limit_seconds=3600,
    )
    schedule = types.ModuleType("vsdd.gates.schedule")
    schedule.wave_scenarios = lambda *a, **k: []
    schedule.move_stories = lambda *a, **k: "W-02"
    saved = sys.modules.get("vsdd.gates.schedule")
    sys.modules["vsdd.gates.schedule"] = schedule
    try:
        return gate_wave.work(ctx)
    finally:
        if saved is not None:
            sys.modules["vsdd.gates.schedule"] = saved
        else:
            sys.modules.pop("vsdd.gates.schedule", None)


def test_xs1_through_the_wave_worker(tmp_path):
    """XS1 through the wave gate's worker: the tests part in mode ids lists
    the base's old failure, which the head has fixed; every JUnit case
    passes and the command exits 1 — the wave gate fails the row with
    exactly the base's one line, where it passed before the rule (the cell
    the finding names). RED FIRST: on the tree before the rule the worker
    answers passed True."""
    ns, ids = _head_fixes_the_old_failure(tmp_path, "xs1w")
    rp.baseline_with(ns, "ingest", parts={
        "tests": {"mode": "ids", "items": list(ids)}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _wave_work(ns, "wave000249xs1000")
    assert out["passed"] is False, out["failures"]
    assert out["failures"] == ["commands.test failed (exit 1)"]


def test_xl1_through_the_wave_worker(tmp_path):
    """XL1 through the wave gate's worker: the lint part in mode ids, and
    the command exits 1 with a SARIF that lists nothing — the wave gate
    fails the row with exactly the base's one line, where it passed before
    the rule (the cell the finding names). RED FIRST on the tree before the
    rule."""
    ns = _suite_project(tmp_path, "xl1w", old_at_base=False)
    script = ns.root.parent / "xl1w-lint.py"
    script.write_text(LINT_CODE, encoding="utf-8")
    wave_project.set_keys(
        ns.root, "commands",
        lint=f"{sys.executable} {script} 1",
        lint_report="sarif:build/lint.sarif")
    rp.baseline_with(ns, "ingest", parts={"lint": {"mode": "ids", "items": []}})
    rp.set_cycle_baseline(ns, "ingest")
    out = _wave_work(ns, "wave000249xl1000")
    assert out["passed"] is False, out["failures"]
    assert out["failures"] == ["commands.lint failed (exit 1)"]


def test_a_shells_status_at_the_base_is_no_measure(tmp_path):
    """ORCH-1803 at the base measure: a command the lane's shell did not
    exec leaves 128 + the signal's number (137: SIGKILL behind /bin/sh -c
    on this machine), and the two measuring branches read that shape of a
    death by signal like they read the runner's negative value — a finding
    part stays `none` with the reason naming the signal's number, where on
    the tree before the rule the branch recorded {mode exit, exit 137} or
    the unreadable-report excuse. RED FIRST: on the base both branches
    answered a measure."""
    import types

    row = next(one for one in bl.PARTS if one.name == "lint")

    class Hand:
        """The measuring context's run: no process, the shell's status; the
        root and key the output path is built from."""

        def __init__(self, code):
            self.root = tmp_path
            self.key = "hands363"
            self._code = code

        def run(self, command, cwd=None, output=None, **kwargs):
            Path(output).write_text("", encoding="utf-8")
            return types.SimpleNamespace(returncode=self._code)

    bare = types.SimpleNamespace(
        command=lambda key: "the linter" if key == "lint" else "")
    (tmp_path / ".factory" / "local" / "tmp").mkdir(parents=True, exist_ok=True)
    answer = bl._measure_part(Hand(137), row, tmp_path, bare, [], "c0ffee000")
    assert answer[0]["mode"] == "none", answer
    assert "was killed by signal 9 at the base: not measured" in answer[0]["reason"], answer

    tree = tmp_path / "reporting"
    tree.mkdir()
    configured = types.SimpleNamespace(
        command=lambda key: {"lint": "the linter",
                             "lint_report": "sarif:build/lint.sarif"}.get(key, ""))
    answer = bl._measure_part(Hand(137), row, tree, configured, [], "c0ffee001")
    assert answer[0]["mode"] == "none", answer
    assert "was killed by signal 9 at the base: not measured" in answer[0]["reason"], answer
    answer = bl._measure_part(Hand(-9), row, tree, configured, [], "c0ffee002")
    assert answer[0]["mode"] == "none", answer
    assert "was killed by signal 9 at the base: not measured" in answer[0]["reason"], answer


def test_judge_tests_reads_the_shells_status_like_a_signals():
    """ORCH-1803 at the tests judge: the excuse the record's own status
    holds stands for a status no signal can bear — a record that holds the
    shell's 137 (a suite killed at the base behind /bin/sh -c without
    `exec`) excuses nothing, the equality as little as the refusal, and a
    death at this gate by the shell's shape reads in the refusal's note by
    its signal's number. RED FIRST: the tree before the rule excused the
    equality and read the note as another status."""
    def part_with(exit_code):
        return bl.Part(name="tests", mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    equality = bl.judge_tests(part_with(137), ["case-a", "case-b"], own=["case-a"],
                              exit_code=137)
    assert equality.new == ["case-a", "case-b"], equality
    assert "was killed by signal 9 at the baseline" in equality.note, equality
    handed_nothing = bl.judge_tests(part_with(137), ["case-a", "case-b"],
                                    own=["case-a"])
    assert handed_nothing.new == ["case-a", "case-b"], handed_nothing
    assert "was killed by signal 9 at the baseline" in handed_nothing.note
    at_the_gate = bl.judge_tests(part_with(1), ["case-a"], own=["case-a"],
                                 exit_code=143)
    assert at_the_gate.new == ["case-a"], at_the_gate
    assert "was killed by signal 15 at this gate" in at_the_gate.note, at_the_gate
    a_true_status = bl.judge_tests(part_with(2), ["case-a"], own=["case-a"],
                                   exit_code=2)
    assert "while it exits 2 as it did at the baseline" in a_true_status.note
    cannot_start = bl.judge_tests(part_with(126), ["case-a"], own=["case-a"],
                                  exit_code=126)
    assert "cannot start at this gate (exit 126)" in cannot_start.note


def test_judge_findings_reads_the_shells_status_like_a_signals():
    """ORCH-1803 at the findings judge: a record that holds the shell's
    137 excuses nothing at the equality, and a death at this gate by the
    shell's shape refuses by its signal's number, as a negative value's
    death does. RED FIRST: the tree before the rule excused the equality
    and named the death another status."""
    def part_with(exit_code):
        return bl.Part(name="lint", mode="exit", at="a", exit=exit_code, count=0,
                       ids=(), sample=[], reason="")

    equality = bl.judge_findings(part_with(137), exit_code=137, now=None)
    assert equality.failed is True, equality
    assert "was killed by signal 9 at this gate" in equality.note, equality
    at_the_gate = bl.judge_findings(part_with(1), exit_code=143, now=None)
    assert at_the_gate.failed is True, at_the_gate
    assert "was killed by signal 15 at this gate" in at_the_gate.note, at_the_gate
    a_true_status = bl.judge_findings(part_with(2), exit_code=2, now=None)
    assert a_true_status.failed is False, a_true_status
    cannot_start = bl.judge_findings(part_with(2), exit_code=127, now=None)
    assert cannot_start.failed is True
    assert "cannot start at this gate (exit 127)" in cannot_start.note


def test_the_signal_read_of_a_status():
    """ORCH-1803, the reading itself: a negative value, and a status of 129
    up to 128 + the highest signal's number read off the system, are a
    death by signal; 0, the two cannot-start codes, 128 and a status above
    the bound are statuses. The signal's number is the magnitude of a
    negative value and the 128-above remainder of a shell's status. The
    bound is read where the system's own signal names are (C1-1), never
    from ``signal.SIGRTMAX`` — a name macOS's signal module does not
    define."""
    import signal as _

    top = max(_.valid_signals())
    assert bl.signal_ended(-9) and bl.signal_ended(-15) and bl.signal_ended(-1)
    assert bl.signal_ended(129) and bl.signal_ended(137)
    assert bl.signal_ended(143) and bl.signal_ended(128 + top)
    assert not bl.signal_ended(0) and not bl.signal_ended(1)
    assert not bl.signal_ended(126) and not bl.signal_ended(127)
    assert not bl.signal_ended(128) and not bl.signal_ended(128 + top + 1)
    assert bl.signal_number(-9) == 9 and bl.signal_number(-1) == 1
    assert bl.signal_number(137) == 9 and bl.signal_number(143) == 15
    assert bl.signal_number(128 + top) == top


def test_the_signal_read_survives_a_system_without_sigrtmax(tmp_path, monkeypatch):
    """C1-1: the highest signal's number is read from the system's own
    signal names, never from ``signal.SIGRTMAX`` — macOS's signal module
    defines no such name, and on the reading of the first pass every judge
    and the base take with it crashed there with ``AttributeError: module
    'signal' has no attribute 'SIGRTMAX'`` where each had answered before.
    With ``SIGRTMAX`` removed and the system's names stubbed to macOS's 31,
    `signal_ended` reads 137 and 159 as a signal and 160 as a status — and
    the wave gate's worker on the 137 world, the lane's shell having not
    `exec`'d the killer, answers the command's own exit line, as the release
    gate's worker does. RED FIRST on the reading of the first pass, where
    the removed name raises in the reading itself."""
    import signal

    kill = tmp_path / "srts363-kill.py"
    kill.write_text(
        "import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n",
        encoding="utf-8")
    ns = _suite_project(tmp_path, "srts363", old_at_base=True)
    wave_project.set_keys(
        ns.root, "commands",
        test=f"{sys.executable} tools/junit_runner.py; {sys.executable} {kill}")
    rp.baseline_with(ns, "ingest",
                     parts={"tests": {"mode": "ids", "items": _failing(ns)}})
    rp.set_cycle_baseline(ns, "ingest")

    monkeypatch.delattr(signal, "SIGRTMAX", raising=False)
    monkeypatch.setattr(signal, "valid_signals", lambda: range(1, 32))
    assert bl.signal_ended(137) and bl.signal_ended(159)
    assert not bl.signal_ended(160)

    served = _work(ns, "job36300srt000")
    waved = _wave_work(ns, "wave36300srt000")
    assert served["passed"] is False, served["failures"]
    assert served["failures"] == [
        "commands.test failed (exit 137)"], served["failures"]
    assert waved["passed"] is False, waved["failures"]
    assert waved["failures"] == [
        "commands.test failed (exit 137)"], waved["failures"]


def test_the_judges_refuse_a_records_shell_status_at_every_number():
    """ORCH-1803, the sweep over the shell's statuses at the two judges: the
    excuse the record's own status holds stands for no status a signal can
    take — with the record's part in mode exit holding the run's own
    status, the tests judge refuses (the case the report lists is new, the
    note names the signal at the baseline) and the findings judge answers
    failed with the signal named, at every number from 129 to 128 + the
    highest signal's number, so a break typed to one number alone — 137,
    the world the landing measured — turns red. RED FIRST under such a
    break, green whole on the tree it guards."""
    import signal

    top = 128 + max(signal.valid_signals())
    for code in range(129, top + 1):
        tests_part = bl.Part(name="tests", mode="exit", at="a", exit=code,
                             count=0, ids=(), sample=[], reason="")
        answer = bl.judge_tests(tests_part, ["case-a"], own=["case-a"],
                                exit_code=code)
        assert answer.new == ["case-a"], (code, answer)
        assert (f"was killed by signal {code - 128} at the baseline"
                in answer.note), (code, answer)
        lint_part = bl.Part(name="lint", mode="exit", at="a", exit=code,
                            count=0, ids=(), sample=[], reason="")
        findings = bl.judge_findings(lint_part, exit_code=code, now=None)
        assert findings.failed is True, (code, findings)
        assert (f"was killed by signal {code - 128} at this gate"
                in findings.note), (code, findings)
