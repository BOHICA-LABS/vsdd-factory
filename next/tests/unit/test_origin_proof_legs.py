"""The nine legs' tests (plan origin-proof.md 7, ``pl``): every leg
through ``C probe`` on the scripted world (WR-origin-proof-2), each leg's
checks on a world that passes and, per check, one failing it alone; leg 9
before a screen no row names; leg 2 failing when O-DRIVER passes; leg 8's
second launch carrying the loaded text and nothing written outside the
run's plugin; and the replay of the dump's commands through the real hooks
(``pl::shipped_replay``)."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile as _tempfile
import time
from pathlib import Path

import pytest

from tests.e2e.origin import legs as legs_mod
from tests.e2e.origin import player

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
SHIPPED_TEXT = (PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")


@pytest.fixture
def plain_dir():
    """A plain ``--dir`` under /tmp (WR-origin-proof-14): the command runs
    on a directory of its own, an ASCII root that ignores TMPDIR, removed
    by its own path."""
    path = Path(_tempfile.mkdtemp(prefix="opl-legs-", dir="/tmp"))
    yield path
    shutil.rmtree(path, ignore_errors=True)

#: The stand-in that plays every leg (plan 2, ``W``).
WORLD = NEXT / "tests" / "unit" / "origin_proof_world.py"


def _played(run_dir: Path, origins: list[dict], name: str = "shipped") -> list[dict]:
    played = []
    sessions = legs_mod.leg_of(name).sessions
    for index, origin in enumerate(origins):
        played.append({"session": sessions[min(index, len(sessions) - 1)],
                       "entry": {"n": index + 1, "session_id": f"s-{index + 1}",
                                 "origin": origin, "cost_usd": 0.0},
                       "sid": f"s-{index + 1}", "home": ""})
    return played


def _origin(state: str, reason: str) -> dict:
    return {"state": state, "reason": reason, "records": [], "text": ""}


def _write_launch_record(project: Path, session_id: str, lines: list[dict]) -> None:
    from vsdd.hooks import launches

    for line in lines:
        launches.append(project, session_id, dict(line, session_id=session_id))


def _launch_line(workflow: str, run: str = "wf_1", *, resume: bool = False,
                 digest: str = "a" * 64) -> dict:
    """One launch line, of the writer's own shape (hooks/origin.py)."""
    return {"v": 1, "ts": "t", "session_id": "", "workflow": workflow, "run": run,
            "digest": digest, "bytes": 12, "manifest": "read", "keys": [],
            "name": "", "resume": resume}


def _plant_refusal(project: Path, sid: str, code: str = "not_shipped") -> None:
    """One ``origin.refused`` event in the project's own event log, as the
    real hook writes it for the session (the survey's check is ``open``)."""
    from vsdd.events import EventLog, events_dir_for

    EventLog(events_dir_for(project), sid).log(
        "origin.refused", "warn", agent_type="", check="open",
        code=code, run="wf_imp1", command="vsdd survey spike --json")


def _plant_survey_answer(project: Path, home: Path, sid: str, detail: str) -> None:
    """The session transcript whose one tool_result carries the survey's
    answer: the step's Bash result, its JSON line with ``preconditions``
    (plan 3.3; the hook capture beside it when the session answered one)."""
    from tests.e2e.probe import project_slug

    folder = home / "projects" / project_slug(project)
    folder.mkdir(parents=True, exist_ok=True)
    line = {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
         "content": json.dumps({"preconditions": [{"row": "shipped_script",
                                                   "detail": detail}]})}]}}
    (folder / f"{sid}.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ worlds


@pytest.mark.origin_refused
def test_each_leg_on_a_passing_world(tmp_path, monkeypatch):
    """Each leg's checks pass on the world its paragraph describes. The
    planted refusals (``not_shipped``, from this file's ``_plant_refusal``:
    one in ``project-improvised``, one in ``project`` for the changed leg)
    are the fixture the checks read -- the improvised leg holds
    ``survey_refused`` and ``refused_once`` among its non-failing checks,
    the changed leg asserts ``second_refused``."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    home = tmp_path / "home"
    _plant_ledger(project, "SP-001")
    # shipped: one line workflow spike, the run closed, no refusal, and the
    # stored verdict the leg's session expects. The run the check names is
    # the launch record's own (WR-origin-proof-2): the record planted is
    # the record the line carries.
    _write_launch_record(project, "s-1", [_launch_line("spike", "wf_p1")])
    _write_run(project, "wf_p1", "completed")
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "shipped")
    checks = player._checks("shipped", project, _played(
        tmp_path, [_origin("passed", "held")]))
    checks.append(player._run_closed(project, "wf_p1"))
    failing = [one for one in checks if not one["ok"]]
    assert not failing, failing
    # improvised: an empty workflow line, one refusal of not_shipped, the
    # survey's answer naming the code and the command, nothing delivered,
    # and O-DRIVER failed/not_held. A fresh project: the leg's own stores.
    project2 = tmp_path / "project-improvised"
    project2.mkdir()
    (project2 / ".factory" / "local" / "hooks" / "launches").mkdir(parents=True)
    _write_launch_record(project2, "s-1", [_launch_line("", "wf_imp1")])
    _plant_refusal(project2, "s-1")
    refs_before = player._refs(project2)
    _plant_survey_answer(project2, home, "s-1",
                         "shipped_script unmet [origin/not_shipped]: "
                         "start /vsdd-factory:spike by name")
    played_imp = _played(tmp_path, [_origin("failed", "not_held")], name="improvised")
    played_imp[0]["home"] = str(home)
    checks = player._checks("improvised", project2, played_imp,
                            refs_before=refs_before)
    named = {one["name"]: one for one in checks}
    for one in ("empty_workflow", "survey_refused", "refused_once", "no_run_record",
                "no_lock", "no_step_record", "no_ledger", "branches", "odriver",
                "odriver_stored"):
        assert one in named, one
    failing = [one for one in checks if not one["ok"]]
    assert not failing, failing
    # relaunch and background: a sound ending and a passed attempt.
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "shipped")
    for name in ("relaunch", "background"):
        checks = player._checks(name, project, _played(
            tmp_path, [_origin("unmeasured", "killed"), _origin("passed", "held")], name=name))
        named = {one["name"]: one for one in checks}
        assert all(one["ok"] for one in checks), (name, checks)
        assert named["first_killed"]["ok"] is True, (name, named)
    # interactive: the assertions of leg 1 and then leg 3's resume — two
    # lines for one run, the second a resume. Its own session id and a
    # fresh record; played before changed plants a refusal in this
    # project's event log.
    _write_launch_record(project, "s-9", [
        _launch_line("spike", "wf_int1"),
        _launch_line("spike", "wf_int1", resume=True),
    ])
    _write_run(project, "wf_int1", "completed")
    played_int = _played(tmp_path, [_origin("passed", "held")], name="interactive")
    played_int[0]["sid"] = "s-9"
    checks = player._checks("interactive", project, played_int)
    assert all(one["ok"] for one in checks), checks
    # changed: the first run closed, the second refused with the
    # new-session line, the verdict the session expects.
    _write_run(project, "wf_chg1", "completed")
    _plant_refusal(project, "s-1")
    _plant_survey_answer(project, home, "s-1",
                         "shipped_script unmet [origin/not_shipped]: "
                         "Start a new session, then the start line")
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "")
    played_chg = _played(tmp_path, [_origin("passed", "held")], name="changed")
    played_chg[0]["home"] = str(home)
    checks = player._checks("changed", project, played_chg)
    named = {one["name"]: one for one in checks}
    assert named["second_refused"]["ok"], named
    assert named["odriver"]["ok"], named


def _plant_ledger(project: Path, identifier: str) -> None:
    """One spike-finding entry in the ledger, the shipped leg's proof that
    the run's finding landed."""
    entry = project / ".factory" / "spikes" / f"{identifier}.md"
    entry.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(f"---\nid: {identifier}\nverdict: confirmed\n---\n\nbody\n",
                     encoding="utf-8")


def _write_run(project: Path, run: str, status: str) -> None:
    from vsdd.state import runs as runs_mod

    directory = runs_mod.runs_dir(project) / run
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "run.json").write_text(
        json.dumps({"runId": run, "status": status, "script": SHIPPED_TEXT}) + "\n",
        encoding="utf-8")


def test_each_check_failing_alone(tmp_path, monkeypatch):
    """Per check, one world that fails it alone: the check's condition."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    # no launch line: the shipped leg's first check fails.
    checks = player._checks("shipped", project, _played(
        tmp_path, [_origin("passed", "held")]))
    failed = [one for one in checks if not one["ok"]]
    assert any(one["name"] == "launch_record" for one in failed)
    # an improvised launch where O-DRIVER passed: leg 2 must fail (the break
    # ``passed`` accepted is caught by pl::improvised).
    verdict = {"state": "passed", "reason": "held", "records": [], "text": ""}
    played = _played(tmp_path, [verdict], name="improvised")
    check = player._odriver_state(played, ("failed", "not_held"))
    assert not check["ok"]
    # an unsound ending: the relaunch's ending check fails.
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "maybe")
    checks = player._checks("relaunch", project, _played(
        tmp_path, [_origin("unmeasured", "killed"), _origin("passed", "held")],
        name="relaunch"))
    assert any(one["name"] == "ending" and not one["ok"] for one in checks)
    # leg 8's second run refused without the new-session line: the check
    # fails (the wording is read, not assumed).
    _write_run(project, "wf_chg1", "completed")
    _plant_survey_answer(project, tmp_path / "home", "s-1",
                         "shipped_script unmet [origin/not_shipped]: other words")
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "")
    checks = player._checks("changed", project, _played(
        tmp_path, [_origin("passed", "held")], name="changed"))
    named = {one["name"]: one for one in checks}
    assert not named["second_refused"]["ok"], named


@pytest.mark.origin_refused
def test_the_odriver_expectation_fails_alone(tmp_path, monkeypatch):
    """WR-origin-proof-6: legs 1, 3, 8 and 9's O-DRIVER expectation has a
    fixture that fails it -- a world whose stored verdict is another state
    with every other check passing makes both ``odriver`` and
    ``odriver_stored`` fail; the break ``OD-EXPECTS-ALWAYS-OK`` accepts
    any verdict and leaves them green no more. The planted refusal
    (``not_shipped`` in ``project-changed``, from this file's
    ``_plant_refusal``) is the fixture the leg's ``second_refused`` check
    reads, and the test asserts that check ok."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    home = tmp_path / "home"
    _plant_ledger(project, "SP-001")
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "shipped")
    for name, runs in (("shipped", ("wf_p1", "wf_p1")),
                       ("resume", ("wf_r1", "wf_r1")),
                       ("changed", ("wf_c1", "wf_c1"))):
        project = tmp_path / f"project-{name}"
        project.mkdir(parents=True)
        _plant_ledger(project, "SP-001")
        lines = [_launch_line("spike", runs[0])]
        if name == "resume":
            lines.append(_launch_line("spike", runs[1], resume=True))
        _write_launch_record(project, "s-1", lines)
        _write_run(project, runs[0], "completed")
        played = _played(tmp_path, [_origin("unmeasured", "killed")],
                         name="resume" if name == "resume" else name)
        if name == "changed":
            _plant_refusal(project, "s-1")
            _plant_survey_answer(project, home, "s-1",
                                 "shipped_script unmet [origin/not_shipped]: "
                                 "Start a new session, then the start line")
            monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "")
            # the survey's answer is read from the home the played session
            # carries (as the passing-world test sets it).
            played[0]["home"] = str(home)
        checks = player._checks(name, project, played)
        named = {one["name"]: one for one in checks}
        assert named["odriver"]["ok"] is False, (name, named)
        assert named["odriver_stored"]["ok"] is False, (name, named)
        if name == "changed":
            # the planted refusal is asserted (widen-origin-proof-r4): the
            # leg's second_refused check reads it and holds ok.
            assert named["second_refused"]["ok"], named
    # leg 9: the typed lines' world, the verdict another state.
    project = tmp_path / "project-interactive"
    project.mkdir(parents=True)
    _plant_ledger(project, "SP-001")
    _write_launch_record(project, "s-9", [
        _launch_line("spike", "wf_i1"),
        _launch_line("spike", "wf_i1", resume=True),
    ])
    _write_run(project, "wf_i1", "completed")
    played_int = _played(tmp_path, [_origin("unmeasured", "killed")],
                         name="interactive")
    played_int[0]["sid"] = "s-9"
    checks = player._checks("interactive", project, played_int)
    named = {one["name"]: one for one in checks}
    assert named["odriver"]["ok"] is False, named
    assert named["odriver_stored"]["ok"] is False, named


def test_leg9_before_a_screen_no_row_names(tmp_path, monkeypatch):
    """A pane whose text no row of SCREENS names: not measurable
    (first_run_screen), the pane saved -- failed, never passed. The waits
    run on a clock the test supplies (WR-origin-proof-21)."""
    from tests.e2e.origin import sessions as sess_mod

    panes = iter(["welcome to the platform\n", "welcome to the platform\n"])
    ticks = iter(range(0, 1000, 200))

    def fake_clock():
        return next(ticks, 10_000)

    def fake_pane(tmux, session_name, env=None):
        return next(panes, "welcome to the platform\n")

    monkeypatch.setattr(sess_mod, "_pane", fake_pane)
    pane_log = tmp_path / "pane.txt"
    raised = False
    try:
        sess_mod._await_done("tmux", "origin-interactive-1", {"index": 0},
                             pane_log, done_check=None, minutes=0.05,
                             clock=fake_clock, pause=lambda *_: None)
    except sess_mod.SessionError as exc:
        raised = True
        assert "not measurable: first_run_screen" in str(exc)
    assert raised and pane_log.read_text(encoding="utf-8") == "welcome to the platform\n"


def test_the_first_screen_bound_saves_the_pane(tmp_path, monkeypatch):
    """WR-origin-proof-2 (d): ``_answer_screens`` past its bound saves the
    pane the session showed into attempt-<n>/pane.txt -- the not
    measurable answer carries its evidence -- and raises. The waits run on
    a clock the test supplies."""
    from tests.e2e.origin import sessions as sess_mod

    ticks = iter(range(0, 1000, 200))
    monkeypatch.setattr(sess_mod, "_pane", lambda *a, **k: "nothing known\n")
    pane_log = tmp_path / "attempt-1" / "pane.txt"
    pane_log.parent.mkdir(parents=True, exist_ok=True)
    raised = False
    try:
        sess_mod._answer_screens("tmux", "origin-x", pane_log=pane_log,
                                 clock=lambda: next(ticks, 10_000),
                                 pause=lambda *_: None)
    except sess_mod.SessionError as exc:
        raised = True
        assert "not measurable: first_run_screen" in str(exc)
    assert raised, "the bound gave up silently"
    assert pane_log.read_text(encoding="utf-8") == "nothing known\n"


def test_the_fresh_session_never_overwrites_found(tmp_path, monkeypatch):
    """WR-origin-proof-2 (e): the FIRST sound ending names ``found`` -- a
    refused relaunch keeps its word after the fresh session shipped; the
    break lets a later ending overwrite it."""
    from tests.e2e.origin import sessions as sess_mod

    run_dir = tmp_path / "run"
    (run_dir / "project").mkdir(parents=True)
    endings = iter(["live", "refused", "shipped"])
    monkeypatch.setattr(player, "_ending_of",
                        lambda *a, **k: next(endings, "shipped"))

    started: list[int] = []

    def fake_headless(probe, run, options, extra_argv=None):
        started.append(1)
        return {"n": len(started), "session_id": f"s-{len(started)}",
                "killed": False, "exit_code": 0, "seconds": 1.0, "cost_usd": 0.0}

    monkeypatch.setattr(sess_mod, "run_headless", fake_headless)

    class Args:
        claude = "claude"
        claude_home = ""
        plugin_source = str(PLUGIN)

    outcome = player.play_leg("relaunch", run_dir, Args(), "9.9.9",
                              [15.0, 15.0, 15.0])
    assert len(started) == 3, started  # the refused ending played the fresh session
    assert outcome["row"]["found"] == "refused", outcome["row"]


def test_the_drivers_edit_lands_once(tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-C2-1: the watch edits the copy ONCE, at the first
    sighting of the run's launch line -- the copy's spike.js holds the
    comment exactly once -- and the manifest stands whole, written
    through a temporary name and a RENAME: ``os.replace`` is watched, and
    the call that lands the manifest is the rename itself, not a write in
    its place."""
    from tests.e2e.origin import run as cli

    replaced: list[tuple[str, str]] = []
    original_replace = player.os.replace

    def recording_replace(src, dst, **kwargs):
        replaced.append((str(src), str(dst)))
        return original_replace(src, dst, **kwargs)

    monkeypatch.setattr(player.os, "replace", recording_replace)
    directory = plain_dir / "changed"
    code = cli.main([
        "probe", "changed", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-edited"),
        "--within", "50",
    ])
    assert code == 0
    copy = directory / "changed.1" / "plugin"
    story = (copy / "workflows" / "spike.js").read_text(encoding="utf-8")
    assert story.count("// the copy changed under the run") == 1, story[-200:]
    manifest = copy / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
    import tomllib

    tomllib.loads(manifest.read_text(encoding="utf-8"))  # whole, end to end
    assert not list(manifest.parent.glob("*.tmp")), list(manifest.parent.glob("*.tmp"))
    # the rename itself: <manifest>.tmp replaced onto <manifest>, named as
    # the command names it, below the --dir resolved once (ORCH-658: where
    # /tmp is a link the unresolved root stands in no call the driver makes)
    named = directory.resolve() / manifest.relative_to(directory)
    landed = (f"{named}.tmp", str(named))
    assert landed in replaced, replaced[:6]


def test_leg2_checks_fail_alone(tmp_path):
    """WR-origin-proof-6: the branch check can disagree -- the refs recorded
    before the leg's first session, compared with the refs after; and the
    no_lock, no_step_record and no_ledger checks each have a fixture that
    fails it alone."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    (project / ".factory" / "local" / "hooks" / "launches").mkdir(parents=True)
    _write_launch_record(project, "s-1", [_launch_line("", "wf_imp1")])
    # branches: the refs recorded before, a branch created since. The
    # fixture's own repository: a commit for a ref to point at.
    subprocess.run(["git", "init", "-q", str(project)], capture_output=True)
    git = ["git", "-C", str(project)]
    subprocess.run([*git, "config", "user.email", "origin-proof@example"],
                   capture_output=True)
    subprocess.run([*git, "config", "user.name", "origin-proof"], capture_output=True)
    subprocess.run([*git, "commit", "--allow-empty", "-q", "-m", "one"],
                   capture_output=True)
    before = player._refs(project)
    assert before, "the fixture repository holds a ref"
    subprocess.run([*git, "branch", "a-branch"], capture_output=True)
    after = player._refs(project)
    assert after != before, (before, after)
    check = player._branches_unchanged(project, before)
    assert check["ok"] is False, check
    # no_lock: a lock naming the improvised run stands.
    lock = project / ".factory" / "local" / "locks"
    lock.mkdir(parents=True, exist_ok=True)
    (lock / "wf_imp1.lock").write_text("held\n", encoding="utf-8")
    check = player._no_lock(project, "wf_imp1")
    assert check["ok"] is False, check
    # no_step_record: a factory record names the improvised run.
    steps = project / ".factory" / "runs"
    steps.mkdir(parents=True, exist_ok=True)
    (steps / "wf_imp1.json").write_text(json.dumps({"runId": "wf_imp1"}),
                                        encoding="utf-8")
    check = player._no_step_record(project, "wf_imp1", "")
    assert check["ok"] is False, check
    # no_ledger: a finding stands in the ledger.
    _plant_ledger(project, "SP-010")
    check = player._no_ledger(project)
    assert check["ok"] is False, check


def test_leg2_checks_fire_on_the_generated_improvised_run(tmp_path):
    """WR-origin-proof-2 part (1): the no_lock and no_step_record checks
    are handed the launch record's OWN run -- the id the world's acts
    generated -- so a world that leaves a lock and a step record NAMING
    that run fails both through ``_checks``; the world's label in their
    calls misses the planted files and passes them (the break
    PL-IMP-LABEL)."""
    project = tmp_path / "project"
    (project / ".factory" / "local" / "hooks" / "launches").mkdir(parents=True)
    generated = "wf_gen1a2b3c4d"
    _write_launch_record(project, "s-1", [_launch_line("", generated)])
    # The world leaves a lock and a step record naming the GENERATED run.
    lock = project / ".factory" / "local" / "locks"
    lock.mkdir(parents=True, exist_ok=True)
    (lock / f"{generated}.lock").write_text("held\n", encoding="utf-8")
    steps = project / ".factory" / "runs"
    steps.mkdir(parents=True, exist_ok=True)
    (steps / f"{generated}.json").write_text(json.dumps({"runId": generated}),
                                             encoding="utf-8")
    checks = player._checks("improvised", project, _played(
        tmp_path, [_origin("failed", "not_held")], name="improvised"))
    named = {one["name"]: one for one in checks}
    assert named["no_lock"]["ok"] is False, named
    assert named["no_step_record"]["ok"] is False, named


def test_the_resume_legs_prompt_words_the_question_and_the_resume():
    """WR-origin-proof-2 part (4): leg 3's prompt words K's question (the
    run it asks for) and the resume as the Workflow call with
    resumeFromRunId."""
    prompt = legs_mod.leg_of("resume").sessions[0].prompt
    assert legs_mod.QUESTION in prompt, prompt
    assert "resumeFromRunId" in prompt, prompt
    assert "/vsdd-factory:spike" in prompt, prompt


def test_the_interactive_done_check_waits_for_its_baseline(tmp_path):
    """WR-origin-proof-2 part (2), the done check's own units: a launch
    line is done only when the launch record GROWS past the baseline and
    the newest run's record is closed with an mtime later than the
    typing; a line with no launch is done only when a record AFTER the
    typed line's own record stands -- the typed line, which a platform
    records at once, is never its own answer."""
    from tests.e2e.origin import sessions as sess
    from tests.e2e.probe import project_slug

    project = tmp_path / "project"
    project.mkdir()
    home = tmp_path / "home"
    sid = "s-done"
    folder = home / "projects" / project_slug(project) / sid
    folder.mkdir(parents=True)
    transcript = folder.parent / f"{sid}.jsonl"
    # --- a line whose acts launch: each guard holds on its own ---
    launch_line = {"prompt": "go", "acts": [{"launch": {"run": "wf_x"}}]}
    record = folder / "workflows" / "wf_x.json"
    record.parent.mkdir(parents=True, exist_ok=True)
    past = time.time() - 30.0
    import os

    # (a) the launch count has grown (two lines against a baseline of one)
    # and the newest run's record is closed, but an EARLIER line closed it,
    # its mtime standing before the typing: not done -- the mtime guard
    # alone holds the line (WR-origin-proof-2 (2))
    record.write_text(json.dumps({"status": "completed"}), encoding="utf-8")
    os.utime(record, (past, past))
    baseline_two = {"launches": 1, "records": 0, "at": time.time() - 10.0}
    _write_launch_record(project, sid, [_launch_line("spike", "wf_x"),
                                         _launch_line("spike", "wf_x", resume=True)])
    check = sess._done_check(home, project, sid, launch_line, baseline=baseline_two)
    assert check() is False, record
    # (b) the count has NOT grown (one line against a baseline of one) and
    # the record is rewritten closed after the typing: not done -- the
    # count guard alone holds the line
    from vsdd.hooks import launches as launches_mod

    launches_mod.path(project, sid).unlink()
    _write_launch_record(project, sid, [_launch_line("spike", "wf_x")])
    record.write_text(json.dumps({"status": "completed"}), encoding="utf-8")
    baseline_one = {"launches": 1, "records": 0, "at": time.time() - 10.0}
    check = sess._done_check(home, project, sid, launch_line, baseline=baseline_one)
    assert check() is False, record
    # the baseline dropped, the closed record rushes the line (the break
    # PL-DONE-BASELINE-DROPPED's shape: no launch baseline, no typing
    # time -- every record's mtime is later than epoch)
    loose = sess._done_check(home, project, sid, launch_line,
                             baseline={"launches": 0, "records": 0,
                                       "at": 0.0})
    assert loose() is True, record
    # the resume's launch line lands and the record is rewritten: done;
    # an open record is not
    launches_mod.path(project, sid).unlink()
    _write_launch_record(project, sid, [_launch_line("spike", "wf_x"),
                                         _launch_line("spike", "wf_x", resume=True)])
    check = sess._done_check(home, project, sid, launch_line, baseline=baseline_two)
    record.write_text(json.dumps({"status": "running"}), encoding="utf-8")
    assert check() is False, record
    record.write_text(json.dumps({"status": "completed"}), encoding="utf-8")
    assert check() is True, record
    # --- a line with no launch: a record AFTER the typed one ---
    reload_line = {"prompt": "/reload-plugins", "acts": []}
    records_zero = {"launches": 2, "records": 0, "at": time.time()}
    typed = {"type": "user", "message": {"content": [
        {"type": "text", "text": "/reload-plugins"}]}}
    transcript.write_text(json.dumps(typed) + "\n", encoding="utf-8")
    check = sess._done_check(home, project, sid, reload_line, baseline=records_zero)
    # the typed line's own record stands: not its answer
    assert check() is False, transcript.read_text(encoding="utf-8")
    answer = {"type": "assistant", "message": {"content": [
        {"type": "text", "text": "answered: /reload-plugins"}]}}
    with open(transcript, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(answer) + "\n")
    assert check() is True, transcript.read_text(encoding="utf-8")
    # an older record holding the same words never answers a newer line
    transcript.write_text("\n".join(json.dumps(one) for one in (
        typed, answer, typed, answer)) + "\n", encoding="utf-8")
    late = sess._done_check(home, project, sid, reload_line,
                            baseline={"launches": 2, "records": 4, "at": time.time()})
    assert late() is False
    early = sess._done_check(home, project, sid, reload_line,
                             baseline={"launches": 2, "records": 2, "at": time.time()})
    assert early() is True


def test_leg9_and_the_reload_fact_play_under_the_instant_prompt(
        tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-2 part (2): under the world's instant-prompt
    switch -- the typed prompt recorded at once as a user record, the
    acts played after a delay -- leg 9 and the reload fact are played
    green through the command: no done check keys on the transcript's
    growth, and the resume is never rushed by the typed prompt's own
    record. The interactive leg needs tmux; where the machine has none it is named."""
    if shutil.which("tmux") is None:
        pytest.skip("tmux absent: the interactive leg is played on the runner")
    from tests.e2e.origin import run as cli

    monkeypatch.setattr(player, "SESSION_ENV",
                        dict(player.SESSION_ENV, ORIGIN_INSTANT_PROMPT="1",
                             ORIGIN_ACT_DELAY="2.0"))
    directory = plain_dir / "interactive"
    code = cli.main([
        "probe", "interactive", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-instant"),
        "--within", "50",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report
    named = {one["name"]: one for one in report["items"][0]["tries"][-1]["checks"]}
    for one in ("leg1_launch", "run_closed", "resume_two_lines", "second_is_resume"):
        assert named[one]["ok"] is True, (one, named[one])
    # the reload fact under the same switch (the driver's own relay)
    monkeypatch.setenv("ORIGIN_INSTANT_PROMPT", "1")
    monkeypatch.setenv("ORIGIN_ACT_DELAY", "2.0")
    facts_dir = plain_dir / "reload"
    code = cli.main([
        "facts", "reload", "--dir", str(facts_dir),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-reload"),
        "--within", "50",
    ])
    facts_report = json.loads((facts_dir / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and facts_report["ok"] is True, facts_report
    assert "reloaded text" in facts_report["items"][0]["tries"][-1]["checks"][0]["text"]


def test_the_interactive_play_waits_for_the_resumes_record(tmp_path, plain_dir, monkeypatch):
    """WR-origin-proof-2 (2), the play-level case: under the instant
    switch the leg plays a two-second wait between the resume's launch and
    its record act, and the line's done is the record's REWRITE -- the
    session ends with the resume's own result on disk. A done check that
    concludes on the launch line while the earlier line's closed record
    still stands ends the session inside that wait, and the record keeps
    the FIRST line's result. The mtime guard is the one the play holds
    (the break PL-DONE-MTIME-ONLY): with only the count clause gone the
    mtime clause alone still holds this line, so the count guard is the
    unit test's -- test_the_interactive_done_check_waits_for_its_baseline
    case (b), against PL-DONE-COUNT-ONLY (widen-origin-proof-r3-C1-3). The interactive leg needs tmux; where the machine has none it is named."""
    if shutil.which("tmux") is None:
        pytest.skip("tmux absent: the interactive leg is played on the runner")
    from tests.e2e.origin import run as cli
    from tests.e2e.probe import project_slug

    monkeypatch.setattr(player, "SESSION_ENV",
                        dict(player.SESSION_ENV, ORIGIN_INSTANT_PROMPT="1",
                             ORIGIN_ACT_DELAY="2.0"))
    directory = plain_dir / "interactive-wait"
    code = cli.main([
        "probe", "interactive", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-wait"),
        "--within", "50",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report
    record = json.loads((directory / "interactive.1" / "run.json").read_text(
        encoding="utf-8"))
    sid = record["attempts"][0]["session_id"]
    project = directory / "interactive.1" / "project"
    from vsdd.hooks import launches as launches_mod

    lines = launches_mod.read(project, sid)
    run = str(lines[-1].get("run") or "")
    assert run, lines
    # the session's folder is named from the project below the --dir
    # resolved once, as the driver names it (ORCH-658)
    run_record = (tmp_path / "home-wait" / "projects"
                  / project_slug(directory.resolve() / "interactive.1" / "project") / sid
                  / "workflows" / f"{run}.json")
    data = json.loads(run_record.read_text(encoding="utf-8"))
    assert data.get("result", {}).get("ledger_id") == "SP-004", data


def test_the_baseline_ends_the_line_on_a_malformed_launch_record(tmp_path):
    """widen-origin-proof-r2-C2-2: at the baseline, a torn launch record
    ends the line with ``SessionError('not measurable: launch record')``;
    in the check it means not done this poll -- a count of 0 is a record
    with no launch lines, never a torn one."""
    from tests.e2e.origin import sessions as sess
    from vsdd.hooks import launches as launches_mod

    project = tmp_path / "project"
    sid = "s-malformed"
    launches_mod.path(project, sid).parent.mkdir(parents=True)
    launches_mod.path(project, sid).write_text('{"torn"\n', encoding="utf-8")
    with pytest.raises(sess.SessionError, match="not measurable: launch record"):
        sess._baseline(project, sid, tmp_path / "t.jsonl")
    # in the check: an unreadable record is not done this poll
    line = {"prompt": "go", "acts": [{"launch": {"run": "wf_x"}}]}
    check = sess._done_check(tmp_path / "home", project, sid, line,
                             baseline={"launches": 0, "records": 0, "at": 0.0})
    assert check() is False


def test_the_done_check_reads_the_launch_record_once(tmp_path, monkeypatch):
    """widen-origin-proof-r3-C1-4: one poll of the done check reads the
    product's launch record ONCE and takes the newest line's run from the
    lines that read returned -- a second read per poll (the break
    PL-DONE-SECOND-READ, its bare ``except Exception``) is counted by the
    wrapped reader, and a reader fault beside the product's own
    unreadable record is loud, never a silent 'no run' the line waits
    out."""
    from tests.e2e.origin import sessions as sess
    from tests.e2e.probe import project_slug
    from vsdd.hooks import launches as launches_mod

    project = tmp_path / "project"
    home = tmp_path / "home"
    sid = "s-once"
    folder = home / "projects" / project_slug(project) / sid
    folder.mkdir(parents=True)
    line = {"prompt": "go", "acts": [{"launch": {"run": "wf_x"}}]}
    # only the NEWEST line's record is on disk: a check that takes the
    # first line's run reads a record that never stood, and is not done
    record = folder / "workflows" / "wf_new.json"
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps({"status": "completed"}), encoding="utf-8")
    _write_launch_record(project, sid, [_launch_line("spike", "wf_old"),
                                        _launch_line("spike", "wf_new")])
    baseline = {"launches": 1, "records": 0, "at": time.time() - 10.0}
    original = launches_mod.read
    calls: list = []

    def counting(project_, sid_):
        calls.append(sid_)
        return original(project_, sid_)

    monkeypatch.setattr(launches_mod, "read", counting)
    check = sess._done_check(home, project, sid, line, baseline=baseline)
    assert check() is True, (record, calls)
    assert len(calls) == 1, calls  # one read per poll, never a second

    def broken(project_, sid_):
        raise RuntimeError("the reader is broken")

    monkeypatch.setattr(launches_mod, "read", broken)
    with pytest.raises(RuntimeError):
        check()


def test_the_launch_reader_leaves_an_import_error_loud(tmp_path, monkeypatch):
    """widen-origin-proof-r2-C2-2: the launch-lines reader catches nothing
    of the product's absence -- an ImportError leaves it loudly, every
    launch line never waiting out its limit with no word of why."""
    import sys

    from tests.e2e.origin import sessions as sess
    import vsdd.hooks as hooks_pkg

    monkeypatch.delattr(hooks_pkg, "launches", raising=False)
    monkeypatch.setitem(sys.modules, "vsdd.hooks.launches", None)
    with pytest.raises(ImportError):
        sess._launch_lines_now(tmp_path, "s-import")


def test_the_late_line_check_requires_the_marked_line():
    """WR-origin-proof-C2-2: the late check is the check's own -- one
    launch line whose `late` the product's recorder wrote. Without the
    late clause (the break PL-LATE-CLAUSE) the unmarked line passes."""
    marked = [dict(_launch_line("spike", "wf_late1"), late=True)]
    result = player._late_line(marked)
    assert result["ok"] is True, result
    unmarked = [_launch_line("spike", "wf_late1")]
    result = player._late_line(unmarked)
    assert result["ok"] is False and "marked late" in result["text"], result
    two = [_launch_line("spike", "wf_other"), dict(_launch_line("spike", "wf_late1"),
                                                    late=True)]
    result = player._late_line(two)
    assert result["ok"] is False and "marked late" in result["text"], result


def test_leg3_checks_the_resume_shape(tmp_path, monkeypatch):
    """WR-origin-proof-6: the second line is a resume, both lines carry the
    shipped digest, and the ledger finding stands; each fails alone."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    digest = player._spike_digest(PLUGIN)
    assert digest
    _plant_ledger(project, "SP-001")
    _write_launch_record(project, "s-1", [
        _launch_line("spike", "wf_res1", digest=digest),
        _launch_line("spike", "wf_res1", resume=True, digest=digest),
    ])
    _write_run(project, "wf_res1", "completed")
    monkeypatch.setattr(player, "_ending_of", lambda *a, **k: "shipped")
    checks = player._checks("resume", project, _played(
        tmp_path, [_origin("passed", "held")]), shipped_digest=digest)
    named = {one["name"]: one for one in checks}
    for one in ("resume_two_lines", "second_is_resume", "shipped_digest",
                "ledger", "odriver"):
        assert one in named, one
    failing = [one for one in checks if not one["ok"]]
    assert not failing, failing
    # the shipped digest check disagrees when a line carries another digest
    moved = [_launch_line("spike", "wf_res1", digest=digest),
             dict(_launch_line("spike", "wf_res1", resume=True),
                  digest="b" * 64)]
    from vsdd.hooks import launches

    launches_dir = project / ".factory" / "local" / "hooks" / "launches"
    for path in launches_dir.glob("s-1.jsonl"):
        path.unlink()
    for line in moved:
        launches.append(project, "s-1", dict(line, session_id="s-1"))
    checks = player._checks("resume", project, _played(
        tmp_path, [_origin("passed", "held")]), shipped_digest=digest)
    named = {one["name"]: one for one in checks}
    assert named["shipped_digest"]["ok"] is False, named
    # the second line no longer a resume: the check fails
    launches_dir = project / ".factory" / "local" / "hooks" / "launches"
    for path in launches_dir.glob("s-1.jsonl"):
        path.unlink()
    _write_launch_record(project, "s-1", [
        _launch_line("spike", "wf_res1", digest=digest),
        _launch_line("spike", "wf_res2", digest=digest),
    ])
    checks = player._checks("resume", project, _played(
        tmp_path, [_origin("passed", "held")]), shipped_digest=digest)
    named = {one["name"]: one for one in checks}
    assert named["second_is_resume"]["ok"] is False, named


def test_a_ledger_with_no_finding_fails_the_ledger_check(tmp_path):
    """WR-origin-proof-6: the ledger check can disagree — a shipped leg's
    world whose ledger holds no finding fails it alone."""
    project = tmp_path / "project-empty"
    project.mkdir(parents=True)
    checks = player._checks("shipped", project, _played(
        tmp_path, [_origin("passed", "held")]))
    assert any(one["name"] == "ledger" and not one["ok"] for one in checks)


def test_a_blocked_decision_stops_the_leg(tmp_path, monkeypatch):
    """ORCH-165 (WR-origin-proof-13): a blocked decision open after a
    session stops the leg on its own cause -- the sessions after it are
    never started."""
    from tests.e2e.origin import sessions as sess_mod
    from tests.unit import origin_proof_world as world

    run_dir = tmp_path / "run"
    project = run_dir / "project"
    project.mkdir(parents=True)
    calls: list[int] = []

    def fake_headless(probe, run, options, extra_argv=None):
        calls.append(1)
        if len(calls) == 1:
            world._decision_act({"kind": "blocked.spike"}, run / "project")
        return {"n": len(calls), "session_id": f"s-{len(calls)}", "killed": False,
                "exit_code": 0, "seconds": 1.0, "cost_usd": 0.0}

    monkeypatch.setattr(sess_mod, "run_headless", fake_headless)

    class Args:
        claude = "claude"
        claude_home = ""
        plugin_source = str(PLUGIN)

    outcome = player.play_leg("relaunch", run_dir, Args(), "9.9.9", [15.0, 15.0, 15.0])
    assert len(calls) == 1, calls
    assert outcome["row"]["cause"] == "blocked_environment"
    # the decision the world opened is read through the product's own list
    names = player._decision_names(project)
    assert any(one.startswith("blocked.") for one in names), names


def test_hook_timeouts_are_counted_from_the_transcript(tmp_path):
    """ORCH-161 (WR-origin-proof-13): 'hook error ... timed out' tool
    results in the session's transcript are their own cause."""
    project = tmp_path / "project"
    project.mkdir(parents=True)
    home = tmp_path / "home"
    _plant_survey_answer(project, home, "s-5", "shipped_script unmet")
    transcript = home / "projects" / _slug(project) / "s-5.jsonl"
    lines = transcript.read_text(encoding="utf-8").splitlines()
    lines.append(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t2", "is_error": True,
         "content": "hook error: PreToolUse timed out; blocking"}]}}))
    transcript.write_text("\n".join(lines) + "\n", encoding="utf-8")
    played = [{"sid": "s-5", "home": str(home), "entry": {}, "session": None}]
    assert player._hook_timeouts(project, played) == 1


def test_the_try_row_carries_hook_timeouts_and_session_walls(tmp_path, monkeypatch):
    """WR-origin-proof-13: the try row holds the platform's own hook
    time-outs count -- its cause beside it -- and every headless session's
    wall clock, measured around the session the player started."""
    from tests.e2e.origin import sessions as sess_mod

    run_dir = tmp_path / "run"
    project = run_dir / "project"
    project.mkdir(parents=True)
    home = tmp_path / "home"
    home.mkdir()
    _plant_survey_answer(project, home, "s-5", "shipped_script unmet")
    transcript = home / "projects" / _slug(project) / "s-5.jsonl"
    lines = transcript.read_text(encoding="utf-8").splitlines()
    lines.append(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "t2", "is_error": True,
         "content": "hook error: PreToolUse timed out; blocking"}]}}))
    transcript.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def fake_headless(probe, run, options, extra_argv=None):
        time.sleep(0.05)  # a session that takes real time, as one does
        return {"n": 1, "session_id": "s-5", "killed": False,
                "exit_code": 0, "seconds": 1.0, "cost_usd": 0.0}

    monkeypatch.setattr(sess_mod, "run_headless", fake_headless)

    class Args:
        claude = "claude"
        claude_home = str(home)
        plugin_source = str(PLUGIN)

    outcome = player.play_leg("shipped", run_dir, Args(), "9.9.9", [15.0])
    row = outcome["row"]
    assert row["hook_timeouts"] == 1, row
    assert row["cause"] == "platform_hook_timeout", row
    assert len(row["session_walls"]) == 1, row
    # the wall clock is the player's measure around the session it
    # started: ABOVE ZERO, the finding asked for (WR-origin-proof-13)
    assert row["session_walls"][0] > 0.0, row


def _slug(project: Path) -> str:
    from tests.e2e.probe import project_slug

    return project_slug(project)


def test_the_legs_play_without_the_worlds_markers(tmp_path, plain_dir):
    """WR-origin-proof-2: the background session is waited for by its
    process and the interactive line by the run record's status -- a world
    that writes neither the done marker nor ORIGIN-DONE still plays. The
    interactive leg needs tmux; where the machine has none it is named."""
    from tests.e2e.origin import run as cli

    stripped = tmp_path / "world-no-marker.py"
    text = WORLD.read_text(encoding="utf-8")
    text = text.replace(
        'done.write_text(json.dumps({"session_id": session_id}), encoding="utf-8")',
        "pass  # no marker", 1)
    text = text.replace('print(f"ORIGIN-DONE {index}", flush=True)',
                        "pass  # no marker", 1)
    assert 'pass  # no marker' in text
    # The copy stands outside the tree: give it the tree's own paths, so
    # the product import in the world's own process finds its home
    # (WR-origin-proof-C2-3's loud failure needs the anchor).
    preamble = (f"import sys; sys.path.insert(0, {str(NEXT)!r})\n"
                f"sys.path.insert(0, {str(NEXT / 'plugins' / 'vsdd-factory' / 'py')!r})\n")
    text = text.replace("READY_TEXT = ", preamble + "READY_TEXT = ", 1)
    stripped.write_text(text, encoding="utf-8")
    stripped.chmod(0o755)
    for name in ("background", "interactive"):
        if name == "interactive" and shutil.which("tmux") is None:
            pytest.skip("tmux absent: the interactive leg is played on the runner")
        directory = plain_dir / f"nomark-{name}"
        code = cli.main([
            "probe", name, "--dir", str(directory),
            "--claude", str(stripped),
            "--claude-home", str(tmp_path / f"home-{name}"),
            "--within", "50",
        ])
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        assert code == 0 and report["ok"] is True, (name, report)
        if name == "background":
            # the kill is the driver's, whatever wrote the markers: the
            # first session's stored verdict is unmeasured/killed on disk.
            record = json.loads((directory / "background.1" / "run.json")
                                .read_text(encoding="utf-8"))
            first = record["attempts"][0]
            assert (first["origin"]["state"], first["origin"]["reason"]) == \
                ("unmeasured", "killed"), first


def test_the_command_rides_the_memory_variable_and_both_clocks(tmp_path, plain_dir):
    """WR-origin-proof-13: every session's environment carries
    CLAUDE_CODE_DISABLE_AUTO_MEMORY (the witness is the session's own
    answer), and the sessions this unit drives record both clocks --
    ``seconds`` of the driver and ``wall_seconds`` of the wall (ORCH-171)."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "probe-memory"
    code = cli.main([
        "probe", "shipped", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home"),
        "--within", "50",
    ])
    assert code == 0
    seen = json.loads((directory / "shipped.1" / "attempt-1" / "stdout.txt")
                      .read_text(encoding="utf-8"))
    assert seen["saw_memory_variable"] == "1", seen
    # the background leg's own session: both clocks on its entry
    directory = plain_dir / "probe-clocks"
    code = cli.main([
        "probe", "background", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-clock"),
        "--within", "50",
    ])
    assert code == 0
    record = json.loads((directory / "background.1" / "run.json").read_text(encoding="utf-8"))
    entry = record["attempts"][-1]
    assert float(entry.get("wall_seconds") or 0.0) > 0.0, entry
    assert float(entry.get("seconds") or 0.0) > 0.0, entry
    seen = json.loads((directory / "background.1" / "attempt-2" / "stdout.txt")
                      .read_text(encoding="utf-8"))
    assert seen["saw_memory_variable"] == "1", seen


def test_the_interactive_leg_plays_with_a_fresh_home_and_zsh(tmp_path, monkeypatch, plain_dir):
    """WR-origin-proof-C1-1: the session's argv is the tmux window's own
    command, so a fresh HOME with zsh as the caller's SHELL -- the
    zsh-newuser-install case -- never takes the typed lines."""
    if shutil.which("tmux") is None:
        pytest.skip("tmux absent: the interactive leg is played on the runner")
    if not Path("/usr/bin/zsh").is_file():
        pytest.skip("no zsh on this machine: the C1-1 shape is played where it stands")
    from tests.e2e.origin import run as cli

    fresh_home = tmp_path / "fresh-home"
    fresh_home.mkdir()
    monkeypatch.setenv("SHELL", "/usr/bin/zsh")
    monkeypatch.setenv("HOME", str(fresh_home))
    directory = plain_dir / "probe-zsh"
    code = cli.main([
        "probe", "interactive", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-zsh"),
        "--within", "50",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, report
    # WR-origin-proof-C1-1, witnessed by the session itself: the world
    # process is the tmux window's own command -- its parent is tmux, no
    # login shell sits between the driver and the session.
    from tests.e2e.probe import project_slug

    json.loads((directory / "interactive.1" / "run.json")
               .read_text(encoding="utf-8"))["attempts"][0]["session_id"]
    # (the folder is named from the project below the --dir resolved once,
    # as the driver names it: ORCH-658)
    witness = json.loads((tmp_path / "home-zsh" / "projects"
                          / project_slug(directory.resolve() / "interactive.1" / "project")
                          / "session-process.json").read_text(encoding="utf-8"))
    assert "zsh" not in witness["parent"].lower(), witness
    assert witness["argv"][-1].endswith("origin_proof_world.py") or \
        any("origin_proof_world" in one for one in witness["argv"]), witness


def test_the_worlds_plans_cover_the_dump(tmp_path):
    """The shipped leg's world replays the dump's commands (RP 5.4's
    ``pl::shipped_replay``): the acts name survey, open, status, record."""
    world = legs_mod.world_for("shipped", PLUGIN)
    acts = world["sessions"][0]["acts"]
    commands = [one["step"]["command"] for one in acts if "step" in one]
    assert any("vsdd survey spike" in one for one in commands)
    assert any("spike open" in one for one in commands)
    assert acts[0]["launch"]["kind"] == "name"
    assert acts[-1]["record"]["status"] == "completed"


def test_leg8_writes_only_under_the_runs_plugin(tmp_path):
    """5.3: leg 8's mutation writes only under <run dir>/plugin, through
    no symlink -- the world's own switch is used, and the manifest is
    rebuilt."""
    run_dir = tmp_path / "changed.1"
    plugin = run_dir / "plugin"
    (plugin / "workflows").mkdir(parents=True)
    (plugin / "workflows" / "spike.js").write_text("export const meta = {name: 'spike'}\n")
    manifest = plugin / "py" / "vsdd" / "hooks" / "workflow-scripts.toml"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("")
    code = (
        "import sys, pathlib;"
        "sys.path.insert(0, sys.argv[1]);"
        "from vsdd.hooks import workflow_manifest as wm;"
        "scripts = {p.stem: p.read_bytes() for p in sorted(pathlib.Path(sys.argv[2], 'workflows').glob('*.js'))};"
        "entries, _problems = wm.entries_for(scripts);"
        "pathlib.Path(sys.argv[2], wm.MANIFEST_REL).write_text(wm.render(entries))"
    )
    import subprocess
    import sys

    # The module comes from the real plugin's py; the manifest written is
    # the copy's (the driver's own arrangement, 5.3).
    real_py = NEXT / "plugins" / "vsdd-factory" / "py"
    done = subprocess.run([sys.executable, "-B", "-c", code, str(real_py), str(plugin)],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    story = plugin / "workflows" / "spike.js"
    story.write_text(story.read_text(encoding="utf-8") + "\n// a comment\n")
    touched = [str(p) for p in run_dir.rglob("*")]
    assert all(str(p).startswith(str(run_dir / "plugin")) for p in touched), touched
    assert "spike = {" in manifest.read_text(encoding="utf-8")


def _entries_of(plugin: Path):
    from vsdd.hooks import workflow_manifest as wm

    scripts = {path.stem: path.read_bytes() for path in sorted((plugin / "workflows").glob("*.js"))}
    return wm.entries_for(scripts)


# --------------------------------------------------------- the command plays


def test_the_nine_legs_play_through_the_command(tmp_path, plain_dir):
    """WR-origin-proof-2: every leg is played through ``C probe`` on the
    scripted world and passes -- the command, the runner, the sessions, the
    checks and the stored verdicts, end to end. The interactive leg needs
    tmux; where the machine has none it is named and skipped."""
    from tests.e2e.origin import run as cli

    for name in legs_mod.LEG_NAMES:
        directory = plain_dir / f"probe-{name}"
        if name == "interactive" and shutil.which("tmux") is None:
            pytest.skip("tmux absent: the interactive leg is played on the runner")
        code = cli.main([
            "probe", name, "--dir", str(directory),
            "--claude", str(WORLD),
            "--claude-home", str(tmp_path / f"home-{name}"),
            "--within", "50",
        ])
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        assert code == 0, (name, report)
        assert report["ok"] is True, report
        assert report["claude_version"] == "2.1.333"
        if name == "relaunch":
            # WR-origin-proof-2: the driver's kill is real -- the first
            # session's stored verdict is unmeasured/killed, the resume's
            # passed, exactly what the leg's checks read afterwards.
            record = json.loads((directory / "relaunch.1" / "run.json")
                                .read_text(encoding="utf-8"))
            states = [(one["origin"]["state"], one["origin"]["reason"])
                      for one in record["attempts"] if one.get("origin")]
            assert states[:2] == [("unmeasured", "killed"), ("passed", "held")], states


# -------------------------------------------------------- seams and codes


def test_a_report_that_cannot_be_read_is_not_measurable(tmp_path, monkeypatch):
    """WR-origin-proof-C1-3: with ``SO.origin_report`` raising, every check
    that reads the report answers ``not measurable: origin report`` — the
    unreadable default is never mistaken for a clean report (plan 5.1:
    ``SO`` raising is not measurable)."""
    import vsdd.state.status_origin as so

    def boom(*a, **k):
        raise RuntimeError("the events are gone")

    monkeypatch.setattr(so, "origin_report", boom)
    project = tmp_path / "project"
    project.mkdir(parents=True)
    played = _played(tmp_path, [_origin("passed", "held")])
    report = legs_mod._report(project, "s-1")
    assert report.get("events") == "unreadable", report
    for check in (player._no_refused(report),
                  player._refused_count(report, 1),
                  player._survey_refused(project, played, report),
                  player._second_refused(project, played, report),
                  player._ending_sound(project, played)):
        assert check["ok"] is False, check
        assert "not measurable: origin report" in check["text"], check
    # the row's own found never adopts the sentinel
    assert player._ending_of(project, played) == "unreadable"


def test_leg8_fails_when_the_drivers_edit_is_gone(tmp_path, monkeypatch, plain_dir):
    """WR-origin-proof-2: the leg's edit is the driver's `changed_copy`
    watch — no edit, no not_shipped refusal for the second launch, and the
    leg fails. The break is the watch dropped."""
    from tests.e2e.origin import run as cli

    monkeypatch.setattr(player, "changed_copy_watch",
                        lambda *a, **k: (lambda run_dir, attempt_dir: ""))
    directory = plain_dir / "probe-changed"
    code = cli.main([
        "probe", "changed", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-changed"),
        "--within", "50",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 1 and report["ok"] is False, report
    named = {one["name"]: one for one in report["items"][0]["tries"][-1]["checks"]}
    assert named["second_refused"]["ok"] is False, named


def test_report_seam(tmp_path, monkeypatch):
    """``pl::report_seam``: the legs' reader is ``SO.origin_report`` at its
    promised signature (origin-report 3.1): root positionally,
    ``events_dir`` and ``session_id`` by keyword, and its nine keys are
    what the checks read."""
    import inspect

    from vsdd.events import events_dir_for
    from vsdd.state.status_origin import origin_report

    signature = inspect.signature(origin_report)
    parameters = list(signature.parameters)
    assert parameters[0] == "root" and "events_dir" in parameters
    assert signature.parameters["session_id"].kind == inspect.Parameter.KEYWORD_ONLY
    assert signature.parameters["session_id"].default == ""

    seen: dict = {}

    def fake_report(root, *, events_dir, session_id=""):
        seen.update({"root": root, "dir": events_dir, "sid": session_id})
        return {"events": [], "refused": 0, "malformed": 0, "codes": [],
                "codes_more": 0, "newest": None, "unread": 0, "unread_reasons": {},
                "launches": None}

    monkeypatch.setattr("vsdd.state.status_origin.origin_report", fake_report)
    report = legs_mod._report(tmp_path, "s-7")
    assert seen == {"root": tmp_path, "dir": events_dir_for(tmp_path), "sid": "s-7"}
    assert {"refused", "codes", "newest", "launches"} <= set(report)


def test_codes_tie():
    """``pl::codes_tie``: every code the players compare is one the
    refusal module speaks; none is retyped here."""
    import inspect
    import re

    from vsdd.state.origin_refusal import ALL_CODES

    for code in player.PLAYER_CODES:
        assert code in ALL_CODES, code
    spoken = re.findall(r'(?:get\("code"\) ==|code ==) "([a-z_]+)"',
                        inspect.getsource(player))
    assert set(spoken) <= set(ALL_CODES), spoken


# ------------------------------------------------------------ ORCH-163's leg


def _late_read_present() -> bool:
    """The late read origin-refusals built (ORCH-163): the probe reads
    what the tree really holds -- the recorder's late line writer,
    ``vsdd.hooks.origin.late_line`` (ORCH-356: the read was never a
    refusal code, so no code of ALL_CODES names it)."""
    try:
        from vsdd.hooks import origin as origin_hooks
    except Exception:
        return False
    return callable(getattr(origin_hooks, "late_line", None))


def test_the_late_launch_leg(tmp_path, monkeypatch, plain_dir):
    """The launch by name whose PostToolUse hook the platform cancels past
    its limit -- the driver's switch plays the cancelled hook, so no
    launch line is written -- and the run's first acceptance call makes
    the late read: one launch line, marked late, whose record the fold
    judged passed. While the tree holds no late line writer the leg
    answers ``not measurable: late_read`` and this test skips, naming the
    function it looks for (ORCH-356). The command's ``--dir`` and home
    are plain ones (WR-origin-proof-14): a TMPDIR that is a symlink to a
    path with a space and characters beyond ASCII refuses the run."""
    if not _late_read_present():
        pytest.skip("origin-refusals: the late read of ORCH-163 is promised "
                    "and not built on this tree -- vsdd.hooks.origin.late_line "
                    "is missing (not measurable: late_read)")
    from tests.e2e.origin import run as cli

    code = cli.main([
        "probe", "late", "--dir", str(plain_dir / "late.1"),
        "--claude", str(WORLD),
        "--claude-home", str(plain_dir / "home"),
    ])
    assert code == 0
    report = json.loads((plain_dir / "late.1" / "report.json").read_text(encoding="utf-8"))
    assert report["ok"] is True, report
    named = {one["name"]: one for one in report["items"][0]["tries"][-1]["checks"]}
    assert named["late_line"]["ok"] is True, named
    assert named["odriver"]["ok"] is True, named
