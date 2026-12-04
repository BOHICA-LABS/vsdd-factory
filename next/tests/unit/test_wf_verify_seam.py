"""The verify workflow's seam tests (plan widen/wave-4/wf-verify.md 7, the
``s`` rows): the real ``survey verify`` (s1), the real ``gate release`` with
the H1 patch key (s2), the script's verdict held to the tool's rebuild over
the dumped records (s3), the real ``story new-fix --verify`` (s4), and the
hook-runner storage of a located review finding (s5). The fixtures are the
survey-build, release and verdicts builders; standard library only, plus the
shipped package."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "verify_scenario.mjs"

from tests.unit import release_project, verdicts_rest_fixtures  # noqa: E402
from tests.unit import survey_build_project as sbp  # noqa: E402
from tests.unit.survey_plan_project import caller_key  # noqa: E402

STORY = sbp.STORY
CYCLE = sbp.CYCLE
WAVE = "w1"


def _prepare(tmp_path):
    """The survey-build sample, through the module's public builders
    (``make``, ``plan_waves``, ``admit``; WR-wf-verify-12: no private import
    from another unit's test file)."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    return root


def _survey(root, workflow, *extra, key=None):
    """One real ``vsdd survey`` call, HOME outside the project, the parsed
    JSON answered."""
    code, out, err = sbp.vsdd(root, "survey", workflow, *extra, "--json",
                              key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


@pytest.fixture(autouse=True)
def _plugin_on_path(monkeypatch: pytest.MonkeyPatch):
    """The shipped package's import root, restored after every test."""
    monkeypatch.syspath_prepend(str(NEXT / "plugins" / "vsdd-factory" / "py"))


# --------------------------------------------------------------- s1: the survey


def test_s1_real_survey_verify(tmp_path, monkeypatch):
    """s1: the real ``survey verify`` answers every key 3.3 reads, typed:
    ``cycle`` a word, ``rounds_used`` an integer, ``waived`` a list,
    ``config.holdout``'s three thresholds numbers, ``config.revise`` an
    object, ``units`` a list, and ``config.frame.first_release`` a boolean
    whose scope the script reads."""
    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    head = sbp.head_of(root)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": head, "base": "",
        "route": "standard", "required": (), "checks": {}, "out_of_date": [],
        "complete": True, "proven": [], "flaky": [],
    })
    from vsdd.state import verdicts as verdicts_mod

    monkeypatch.setattr(verdicts_mod, "verdict",
                        lambda project, subject, workflow="story": {
                            "perimeter": "release", "subject": subject,
                            "head": sbp.head_of(root), "passes": 1,
                            "rounds_used": 1, "outcome": "converged",
                            "reason": "clean", "blocking": [], "advisory": [],
                            "deferred": [], "dismissed": [],
                            "coverage_missing": []}
                        if workflow == "verify" else verdicts_mod.verdict(
                            project, subject, workflow=workflow),
                        raising=False)
    code, data, err = _survey(root, "verify")
    assert code == 0, err
    # Every key 3.3 reads, typed.
    assert data["ok"] is True and data["run_id"], data
    assert isinstance(data["cycle"], str) and data["cycle"]
    assert re_fullmatch_f2(data["cycle"]), "the cycle id fits F2's grammar"
    assert isinstance(data["rounds_used"], int)
    assert isinstance(data["waived"], list)
    assert isinstance(data["units"], list)
    holdout = data["config"]["holdout"]
    for key in ("mean_min", "must_pass_min", "stddev_max"):
        assert isinstance(holdout[key], float), key
    assert isinstance(data["config"]["revise"], dict)
    frame = data["config"]["frame"]
    assert isinstance(frame["first_release"], bool)
    assert isinstance(frame["required"], list)
    assert "adversarial" in frame["required"]
    # The survey's project directory and plugin root feed the script's RUN.
    assert data["project_dir"] and data["plugin_root"]


def re_fullmatch_f2(cycle: str) -> bool:
    """F2: the cycle id's grammar, from the script's own facts."""
    import re

    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", cycle))


# --------------------------------------------------------------- s2: the gate and H1


def test_s2_real_gate_release_diff_patch(tmp_path):
    """s2: the real ``gate release --only baseline``, whole and then served:
    the keys 3.3 reads on each, and H1's ``diff_patch`` holding the patch of
    the measured range with ``metrics.base`` beside it — the range truly
    differs (one more story delivered through the tool's own flow, its base
    the commit before it), and the patch's content is the git diff of the
    range over the integration worktree (WR-wf-verify-11)."""
    root = release_project.make(tmp_path, route="standard", commands={
        "build": "true",
        "lint": "true",
    })
    # A change between the cycle's base and the measured head, so the patch is
    # not empty by construction: one more story admitted and delivered.
    merged = release_project.deliver_story(root, "S-9.91", {"src/other.py": "z = 9\nw = 10\n"})
    assert merged != root.base, "the delivered story moved no head: the range is empty"
    from vsdd.state import worktrees

    worktrees.set_integration(root.root, root.head)
    run_id = _live_run(root.root, _cycle_of(root.root), "sess-s2")
    code, whole, err = _gate(tmp_path, root.root, only="baseline", run=run_id, wait="120")
    assert code in (0, 1), f"{err}\n{json.dumps(whole)[:400]}"
    assert whole.get("ok") is True, whole.get("error")
    assert whole.get("gate", "release") == "release"
    assert whole.get("passed") is True, whole.get("failures")
    sha = whole.get("sha", "")
    assert sha, whole
    metrics = whole.get("metrics") or {}
    assert isinstance(metrics.get("required", []), list)
    assert "baseline" in metrics.get("required", [])
    assert isinstance(metrics.get("needs"), dict)
    assert isinstance(metrics.get("holdout_batches"), list)
    assert "holdout" in metrics
    assert "base" in metrics
    base = metrics.get("base", "")
    assert base and base != sha, "the measured range is empty: the patch comparison is vacuous"
    # The served second call: the same answer, from the store, with the patch beside it.
    code, served, err = _gate(tmp_path, root.root, only="baseline", run=run_id, wait="120")
    assert code in (0, 1), f"{err}\n{json.dumps(served)[:400]}"
    assert served.get("ok") is True, served.get("error")
    assert served.get("sha", "") == sha, "the served answer measured another commit"
    for data in (whole, served):
        patch = data.get("diff_patch", "")
        assert patch, f"no patch on the {'whole' if data is whole else 'served'} answer"
        want = _git_diff(root.root, base, sha)
        got = Path(patch).read_text(encoding="utf-8")
        assert got == want, "the patch is not the git diff of the measured range"
        assert got.strip(), "the patch is empty: the range holds no change"


def _git_diff(root, base: str, sha: str) -> str:
    """The git diff the patch writer is promised to write: over the
    integration worktree, no colour, no external diff driver, read through
    the one git reader the writer itself uses (its trailing-newline rule
    included)."""
    from vsdd.state import gitrun, worktrees

    return gitrun.git(worktrees.integration_path(root),
                      "diff", "--no-color", "--no-ext-diff", base, sha)


def _cycle_of(root):
    """The project's one open cycle id, read from the state's cycles."""
    from vsdd.state.cycles import cycles_open
    for record in cycles_open(root):
        return record.get("id", "")
    return ""


def _live_run(root, cycle: str, session: str) -> str:
    """A live run of the cycle, opened the way the tool opens one."""
    from vsdd.state.runs import run_open

    return run_open(root, workflow="verify", cycle=cycle, session=session)["id"]


def _gate(tmp_path, root, *, only: str, run: str, wait: str = "0"):
    """The real gate release call through the command module, with the
    caller marker the acceptance tests write. While the answer's ``state``
    is ``pending`` — the job still running, the race a loaded machine runs
    against a single bound — the same command is asked again, a bounded
    number of times, as the relay tells a clerk; the answer returned is the
    first that is not pending (wf-verify-r3-C1-2)."""
    import io

    from vsdd.cli import dispatch
    from tests.unit.survey_plan_project import caller_key

    for attempt in range(5):
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(root), "gate", "release", "--only", only,
             "--run", run, "--wait", wait, "--json"],
            stdout=out, stderr=err, stdin_tty=True,
            environ={"HOME": str(tmp_path / "home"), "VSDD_CALLER": caller_key(root)},
        )
        text = out.getvalue()
        whole = (json.loads(text) if text.strip() else {})
        if whole.get("state") != "pending" or attempt == 4:
            return code, whole, err.getvalue()
    raise AssertionError("unreachable: the pending loop is bounded by range(5)")


def test_gate_is_asked_again_while_the_answer_is_pending(tmp_path, monkeypatch):
    """A pending answer — the job still running under the machine's load —
    is asked again, a bounded number of times, and the first answer that is
    not pending is the one _gate returns; a single pending answer is no
    verdict to assert on (wf-verify-r3-C1-2). The stubbed gate answers
    pending once, then whole. The caller marker write_caller leaves stands
    under the root the test gives _gate, under tmp_path, and the working
    directory the test runs from stays empty (co-tests-late-3-C1-1)."""
    from vsdd.cli import dispatch

    answers = iter([
        {"ok": True, "state": "pending",
         "retry": "vsdd -C . gate release --only baseline --run r --wait 120 --json"},
        {"ok": True, "gate": "release", "passed": True, "sha": "abc"},
    ])
    calls = []

    def fake_main(argv, stdout=None, stderr=None, stdin_tty=False, environ=None):
        calls.append(list(argv))
        stdout.write(json.dumps(next(answers)))
        return 0

    monkeypatch.setattr(dispatch, "main", fake_main)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    root = tmp_path / "root"
    root.mkdir()
    code, whole, err = _gate(tmp_path, root, only="baseline", run="r", wait="120")
    assert code == 0, err
    assert whole.get("passed") is True, whole
    assert len(calls) == 2, calls
    assert list(cwd.iterdir()) == [], "the test wrote into the working directory"


# --------------------------------------------------------------- s3: the verdict rebuild


def test_s3_verdict_is_the_tools(tmp_path, monkeypatch):
    """s3: the dumped records — clean, reviewFixed, holdoutFixed,
    holdoutAgain, measuredFixed and reviewerStuck — through the real store
    and the real rounds: ``verdicts.verdict(root, "", workflow="verify")`` is
    the script's verdict — outcome, reason, passes, head and the blocking
    keys (the round fix-measured-verdicts's hold). The D9 dumps
    (``measuredFixed``, ``holdoutFixed``) run a review whose claims are
    empty, so the measurement alone resolves the claim the loop raised
    (WR-wf-verify-6)."""
    from vsdd.state import verdicts

    stored_counts: dict = {}
    for name in ("clean", "reviewFixed", "holdoutFixed", "holdoutAgain", "measuredFixed", "reviewerStuck"):
        dump = _dump(name)
        assert dump["error"] is None, f"{name}: {dump['error']}"
        verdict = dump["result"]["verdicts"][0]
        root = verdicts_project(tmp_path / name)
        run_id = _live_run(root, _cycle_of(root), "sess-s3")
        stored = store_dumped_calls(root, dump, run_id)
        if name in ("measuredFixed", "holdoutFixed"):
            # The D9 isolation: the passed round's reviewer states no claim_checks, so the
            # script's measured lines and the tool's _measured_review are the only resolvers,
            # and the equality below really holds the tool's resolution to the script's.
            seconds = [c for c in dump["calls"]
                       if c["result"].get("step", {}).get("name") == "review-adversary-l1-p2"]
            assert seconds, f"{name}: no second review ran; the D9 claim rides no record"
            for call in seconds:
                assert call["result"]["data"]["claim_checks"] == [], \
                    f"{name}: a reviewer's word masks the measurement (D9)"
        stored_counts[name] = stored
        rounds = _rounds_of(dump)
        for entry in rounds:
            entry["run"] = run_id
        verdicts_rest_fixtures.use_rounds(monkeypatch, rounds, workflow="release")
        rebuilt = verdicts.verdict(root, "", workflow="verify")
        got = (rebuilt["outcome"], rebuilt["reason"], rebuilt["passes"], rebuilt["head"],
               sorted(str(f.get("key", "")) for f in rebuilt["blocking"]))
        want = (verdict["outcome"], verdict["reason"], verdict["passes"], verdict["head"],
                sorted(str(key) for key in verdict["blocking"]))
        if not stored:
            # No verify step record was stored (a frame whose required list holds
            # the baseline alone runs no review): the tool reads every pass of
            # such a run as unanswered — a passed round without its review
            # record is not ok — so it can never say converged. The hold is
            # the tool's own word: failed, no_result.
            assert (rebuilt["outcome"], rebuilt["reason"]) == ("failed", "no_result"), \
                f"{name}: {(rebuilt['outcome'], rebuilt['reason'])}"
        else:
            assert got == want, f"{name}: {got} against {want}"
    # The D9 dumps carry review records: their equality above is the strong one (WR-6).
    assert stored_counts["measuredFixed"] > 0 and stored_counts["holdoutFixed"] > 0, stored_counts


def _rounds_of(dump) -> list:
    """The round entries the dumped gate relay answers hold, in the order the
    run asked them: the list of ``run, round, sha, passed, findings, needs,
    batches, holdout`` records the source's checker requires, with a
    ``batches`` count the tool's measured review reads."""
    rounds: list = []
    number = 0
    for call in dump["relays"]:
        prompt = call["prompt"]
        result = call["result"]
        line = prompt.split("\n").pop()
        if "gate release" not in line:
            continue
        metrics = result.get("metrics") or {}
        entry = {
            "run": "r1",
            "round": 0,
            "sha": result.get("sha", ""),
            "passed": result.get("passed") is True,
            "findings": [] if result.get("passed") else list(result.get("findings") or []),
            "needs": metrics.get("needs", {}),
            "batches": len(metrics.get("holdout_batches", []) or []),
            "holdout": metrics.get("holdout", {"seed": "", "contracts": {}}),
        }
        if "--only baseline" in line:
            number += 1
            entry["round"] = number
            rounds.append(entry)
        elif rounds:
            # the measured answer sharpens the round it follows: its needs,
            # batches and holdout are the round's, and a failed measured
            # check fails the round
            current = rounds[-1]
            entry["round"] = current["round"]
            rounds[-1] = entry if not entry["passed"] or not current["passed"] else {
                **current, "needs": entry["needs"], "batches": entry["batches"],
                "holdout": entry["holdout"]}
    return rounds


def verdicts_project(tmp_path):
    """A store that counts records: the state tree the fixtures build, with
    the verify perimeter's round source standing in for the gate's."""
    from tests.unit import survey_plan_project

    root = survey_plan_project.make(tmp_path)
    return root


def store_dumped_calls(root, dump, run_id: str) -> int:
    from vsdd.state import steps as steps_store

    count = 0
    for call in dump["calls"]:
        result = call["result"]
        step = result.get("step") or {}
        if step.get("workflow") != "verify":
            continue
        step["run"] = run_id
        steps_store.store_step(root, result, call["agent_type"], result.get("head", ""))
        count += 1
    return count


def _dump(name: str) -> dict:
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", name],
        cwd=NEXT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


# --------------------------------------------------------------- s4: new-fix


def test_s4_new_fix_serves_the_finding(tmp_path, monkeypatch):
    """s4: the real ``story new-fix --verify`` over a stored reviewer finding
    answers ``units[0].fixes`` holding its key — the commit a resolution
    claims is the story's own."""
    root = _prepare(tmp_path)
    sbp.wave_closed(root, WAVE)
    key = "code:verify:seam"
    code, survey_data, err = _survey(root, "verify")
    assert code == 0, err
    run_id = survey_data["run_id"]
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {
            "step": {"run": run_id, "workflow": "verify", "name": "review-adversary-l1-p1",
                     "subject": "", "attempt": 1, "method": "review-system", "loop": 1, "pass": 1},
            "status": "done",
            "summary": "a finding",
            "head": sbp.head_of(root),
            "data": {"reviewed_sha": sbp.head_of(root),
                     "findings": [{
                         "key": key, "title": "A defect", "severity": "high", "category": "code",
                         "scope": "unit", "owner": "implementer",
                         "location": {"path": "src/x.py", "line_start": 1, "line_end": 2},
                         "spec_ref": "", "repro": "repro", "observed": "o", "expected": "e",
                     }],
                     "claim_checks": [], "coverage": []},
        },
        "vsdd-factory:adversary",
        sbp.head_of(root),
    )
    verdicts_rest_fixtures.use_rounds(
        monkeypatch,
        [{"run": run_id, "round": 1, "sha": sbp.head_of(root), "passed": True,
          "findings": [], "needs": {}, "batches": 0,
          "holdout": {"seed": "", "contracts": {}}}],
        workflow="release")
    from tests.unit.survey_plan_project import caller_key
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "story", "new-fix", "--verify", "--round", "1",
         "--run", run_id, "--json"],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(tmp_path / "home"), "VSDD_CALLER": caller_key(root)},
    )
    text = out.getvalue()
    data = json.loads(text) if text.strip() else {}
    assert code == 0, f"{err.getvalue()}\n{text}"
    units = data.get("units") or []
    assert units and units[0]["fixes"] == [key], units


# --------------------------------------------------------------- s5: the hook runner


def test_s5_hook_runner_stores_the_located_finding(tmp_path):
    """s5: a located finding of ``review-adversary-l1-p1`` through the hook
    runner is stored under the step's identity, after its blocked twin; the
    subject is "" (D1). Above ``origin-refusals`` this test gains the
    stand-in verdict row and the session keys of ORDER.md 1.2, rule 4."""
    from tests.hooks import rule_projects
    from tests.hooks.test_step_results import a_result, call
    from vsdd.state.steps import steps_list

    p = rule_projects.story_project(tmp_path)
    # A verify record's reviewed tree is the integration worktree: put it at
    # the project head and give the records that commit.
    import subprocess as _sub

    root_head = _sub.run(["git", "-C", str(p.root), "rev-parse", "HEAD"],
                         capture_output=True, text=True, check=True).stdout.strip()
    from vsdd.state import worktrees as _worktrees

    _worktrees.set_integration(p.root, root_head)
    # The located finding's file exists in the project and in the reviewed
    # tree the integration worktree is.
    located_file = p.root / "src" / "x.py"
    located_file.parent.mkdir(parents=True, exist_ok=True)
    located_file.write_text("x = 1\ny = 2\nz = 3\nw = 4\nv = 5\n", encoding="utf-8")
    integrated = _worktrees.integration_path(p.root) / "src" / "x.py"
    integrated.parent.mkdir(parents=True, exist_ok=True)
    integrated.write_text("x = 1\ny = 2\nz = 3\nw = 4\nv = 5\n", encoding="utf-8")

    def verify_result_second(project):
        result = verify_result(head=root_head)
        result["step"]["attempt"] = 2
        return result

    def verify_result(**changes):
        result = a_result(p)
        result["step"].update({"workflow": "verify", "name": "review-adversary-l1-p1",
                               "subject": "", "method": "review-system",
                               "loop": 1, "pass": 1})
        result.update(changes)
        result["data"] = {"reviewed_sha": result.get("head", ""),
                          "findings": [{"key": "code:verify:loc", "title": "t", "severity": "high",
                                        "category": "code", "scope": "unit", "owner": "implementer",
                                        "location": {"path": "src/x.py", "line_start": 1, "line_end": 2},
                                        "spec_ref": "", "repro": "r", "observed": "o", "expected": "e"}],
                          "claim_checks": [], "coverage": []}
        return result

    call(p, verify_result(status="blocked", summary="the tree is unreadable", head=root_head, data={}))
    call(p, verify_result_second(p))
    records = steps_list(p.root, p.run)
    names = [(r["step"]["name"], r["status"], r["step"]["subject"]) for r in records]
    assert ("review-adversary-l1-p1", "blocked", "") in names, names
    assert ("review-adversary-l1-p1", "done", "") in names, names
    stored = [r for r in records if r["status"] == "done"][0]
    assert stored["data"]["findings"][0]["location"]["path"] == "src/x.py"


# ------------------------------------------------- a foreign defect, shown, not worked around


@pytest.mark.xfail(reason="WR-wf-verify-F1 (foreign, W9): the ingest cross test's run_hook call "
                   "passes VSDD_FACTORY_ROOT=<this repository's next/> and pins no VSDD_EVENTS_DIR, "
                   "so the hook's event stream is written into the repository's own "
                   "next/.factory/local/events (the worktree holds 2026-12-02.jsonl with three "
                   "sess-cross-ingest events). Repaired by scoping the events to tmp_path; this "
                   "probe passes once that repair lands.", strict=False)
def test_ingest_cross_test_scopes_its_event_stream():
    """Shows WR-wf-verify-F1 without editing the file (it is W9's): the
    defective call aims the hook at the repository tree and scopes no event
    directory of its own."""
    text = (NEXT / "tests" / "cross" / "test_survey_build__wf_ingest.py").read_text(encoding="utf-8")
    assert "VSDD_EVENTS_DIR" in text, "the ingest cross test pins no event directory beside VSDD_FACTORY_ROOT"
