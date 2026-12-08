"""Round co-final-product-269: the close-out's last product pass.

The cases with no home in a landed file: the proofs' driver's recovery of
a session a kill left behind (ORCH-677 -- the resume reads the killed
attempt as a turn that happened, its row and phase read from the command
it typed), and the person's editor act of the proof driver (ORCH-632,
row 61's answer (a): a member's settings are the person's own edit of the
member's entry in the hub's factory.toml, and the proof's script gains an
``edit`` row the driver performs as the person's own hand). The probe-side
cases of ORCH-677 and of co-final-product-11-C1-1/-C1-2 stand in
tests/unit/test_e2e_probe.py; the hub's own play, shipped script row and
all, in tests/unit/test_proof_drivers_projects.py.

SAFETY OF THIS FILE: no test here starts a real claude program -- every
session is a command.json the test wrote itself; and no test makes a real
``os.kill``/``os.killpg`` call: the recovery plays on folders and
dictionaries alone, and the driver is exercised through its methods, never
as a signalling process.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.e2e.proofs import script as SC
from tests.e2e.proofs.driver import Driver, Stop, play

#: The one prompt an opening row of the test script types (the killed
#: attempt's command carries it; ``/vsdd-factory:feature ...`` is the row
#: `feature` of the phase `feature`, the rider's own example).
FEATURE_PROMPT = "/vsdd-factory:feature Add the median to the summary"

SCRIPT_TOML = '''proof = "script"
recipe = "empty"
max_turns = 10

[caps.drive]
usd = { cheap = 1.0, "*" = 1.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "none"

[[phase]]
name = "ingest"
goal = ["next=done"]
caps = "drive"

  [[phase.open]]
  id = "setup"
  act = "session"
  text = "/vsdd-factory:setup"
  caps = "drive"

[[phase]]
name = "feature"
goal = ["next=done"]
caps = "drive"

  [[phase.open]]
  id = "feature"
  act = "session"
  text = "/vsdd-factory:feature Add the median to the summary"
  caps = "drive"
  effect = { file = "notes/tally.md", defines = "tally" }
'''

FACTORY_BODY = '''[project]
name = "hub"
layout = "hub"

[[repo]]
name = "api"
path = "repos/api"
delivery = {ci = "none", mode = "pr"}

[[repo]]
name = "web"
path = "repos/web"
delivery = {ci = "none", mode = "pr"}
'''


def _script(tmp_path: Path, body: str) -> SC.Script:
    path = tmp_path / "script.toml"
    path.write_text(body, encoding="utf-8")
    return SC.load(path)


def _edit_script(tmp_path: Path, row_block: str) -> SC.Script:
    """One script whose `ingest` phase opens with the given edit row block
    (already indented, or empty for a phase with no rows)."""
    phase = ""
    if row_block:
        phase = f'''
  [[phase.open]]
  id = "members-delivery"
{row_block}'''
    return _script(tmp_path, '''proof = "script"
recipe = "empty"
max_turns = 10

[caps.drive]
usd = { cheap = 1.0, "*" = 1.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "none"

[[phase]]
name = "ingest"
goal = ["next=done"]
caps = "drive"
''' + phase)


def _driver(tmp_path: Path, body: str, *, factory: bool = False) -> Driver:
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    if factory:
        project = run_dir / "project" / ".factory"
        project.mkdir(parents=True)
        (project / "factory.toml").write_text(FACTORY_BODY, encoding="utf-8")
    return Driver(script=_script(tmp_path, body), run_dir=run_dir,
                  project=run_dir / "project")


def _seed_killed_attempt(run_dir: Path, n: int, prompt: str,
                         *, started: bool = True) -> None:
    """An attempt folder a kill left behind: command.json stands, no
    result.json, and no entry in run.json. Every seed of this file means a
    session that HAD started -- run_attempt writes ``pid`` right behind the
    start (ORCH-1569) -- so the pid file stands (an inert number: the
    recovery reads the file's presence, never the pid, and no test of this
    file signals a process); ``started=False`` seeds the world where the
    driver died between the two writes."""
    attempt = run_dir / f"attempt-{n}"
    attempt.mkdir(parents=True, exist_ok=True)
    (attempt / "command.json").write_text(json.dumps({
        "argv": ["claude", "-p", prompt, "--plugin-dir", "plugin"],
        "cwd": str(run_dir / "project"),
        "claude_home": str(run_dir / "claude-home"),
        "removed_env": [],
    }), encoding="utf-8")
    if started:
        (attempt / "pid").write_text("4242", encoding="utf-8")


def _turn(n: int, phase: str, row: str, attempt: int | None) -> dict:
    return {"n": n, "phase": phase, "row": row, "act": "session",
            "prompt": "", "into": "", "session_id": "", "attempt": attempt,
            "tools": "", "workflow": "", "decision": None, "exit_code": 0,
            "killed": False, "seconds": 0.0, "cost_usd": 0.0,
            "agent_starts": 0, "denials": 0, "refused_steps": 0, "runs": [],
            "origin": {}, "expect": "", "snapshot": 0}


# ---------------------------------------------------------------------------
# ORCH-677: the resume reads a killed attempt as a turn that happened.


def test_recover_killed_makes_a_turn_from_the_folder(tmp_path):
    """An attempt folder that holds a command.json and stands in no turn
    and in no run.json entry becomes a killed turn whose row and phase the
    command it typed names, and the phase being played is kept."""
    driver = _driver(tmp_path, SCRIPT_TOML)
    _seed_killed_attempt(driver.run_dir, 2, FEATURE_PROMPT)
    driver.turns.append(_turn(1, "ingest", "setup", 1))
    driver.recover_killed()
    assert len(driver.turns) == 2
    turn = driver.turns[-1]
    assert turn["row"] == "feature"  # the opening row reads done
    assert turn["phase"] == "feature"  # the phase that was being played
    assert turn["killed"] is True
    assert turn["attempt"] == 2
    assert driver.phase().name == "feature"
    # and the row is never typed again: the loop's next_open_row sees it
    assert driver.next_open_row() is None


def test_recover_killed_fixes_a_recovered_turn(tmp_path):
    """A turn the record's own recovery made -- row ``recovered`` -- takes
    its row and phase from the command the attempt typed, so the opening
    row is not typed a second time on the resume."""
    driver = _driver(tmp_path, SCRIPT_TOML)
    _seed_killed_attempt(driver.run_dir, 2, FEATURE_PROMPT)
    (driver.run_dir / "run.json").write_text(json.dumps(
        {"tier": "cheap", "attempts": [
            {"n": 2, "session_id": "sess-killed", "exit_code": None,
             "killed": True, "seconds": 0.0, "cost_usd": 0.0,
             "agent_starts": 0}]}), encoding="utf-8")
    driver.turns.append(_turn(1, "ingest", "setup", 1))
    driver.turns.append(_turn(2, "ingest", "recovered", 2))
    driver.recover_killed()
    assert driver.turns[-1]["row"] == "feature"
    assert driver.turns[-1]["phase"] == "feature"
    assert driver.phase().name == "feature"


def test_recover_killed_leaves_the_drive_row_to_the_loop(tmp_path):
    """A killed attempt whose command typed the phase's drive names no
    opening row: the turn stays ``recovered`` in the phase that was being
    played, and the loop's drive row takes up the run the status names."""
    driver = _driver(tmp_path, SCRIPT_TOML)
    _seed_killed_attempt(driver.run_dir, 2, "/vsdd-factory:drive")
    driver.turns.append(_turn(1, "feature", "feature", 1))
    driver.recover_killed()
    turn = driver.turns[-1]
    assert turn["row"] == "recovered"
    assert turn["phase"] == "feature"
    assert turn["killed"] is True


def test_play_recovers_before_the_loop(tmp_path, monkeypatch):
    """play() recovers before the loop: a driver resumed on a run a kill
    left behind never replays the phase's opening row."""
    driver = _driver(tmp_path, SCRIPT_TOML)
    _seed_killed_attempt(driver.run_dir, 2, FEATURE_PROMPT)
    driver.turns.append(_turn(1, "ingest", "setup", 1))
    recovered = []
    monkeypatch.setattr(driver, "recover_killed",
                        lambda: recovered.append(True))
    monkeypatch.setattr(
        driver, "snapshot",
        lambda: (_ for _ in ()).throw(Stop("status", "stop now")))
    state, stop = play(driver)
    assert recovered == [True]
    assert state == "stopped" and stop.reason == "status"


# The shipped scripts: the three cases the confirmation measured
# (co-final-product-269-C1-1). A test file of this round builds no path
# above the tree `next/`: the scripts are read under `next/tests`.
SCRIPTS = Path(__file__).resolve().parent.parent / "e2e" / "proofs" / "scripts"


def _shipped_driver(tmp_path: Path, name: str) -> Driver:
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    return Driver(script=SC.load(SCRIPTS / f"{name}.toml"), run_dir=run_dir,
                  project=run_dir / "project")


def test_recovery_on_green_keeps_the_feature_phase(tmp_path):
    """co-final-product-269-C1-1, the shipped green.toml: a killed drive
    session of the feature phase -- the phase's own drive prompt, word for
    word the build phase's `drive-open` row -- names no candidate among the
    rows not done of the phase being played and after: the turn stays
    `recovered` in the feature phase, and the driver's phase never moves
    back to build."""
    driver = _shipped_driver(tmp_path, "green")
    _seed_killed_attempt(driver.run_dir, 2, "/vsdd-factory:drive")
    driver.turns.append(_turn(1, "feature", "feature", 1))
    driver.recover_killed()
    turn = driver.turns[-1]
    assert turn["row"] == "recovered"
    assert turn["phase"] == "feature"
    assert driver.phase().name == "feature"

    # the ordinary path: run.py's own recovery stamped its turn with the
    # record's first phase; the phase being played is read from the last
    # turn that is not a recovered one
    driver = _shipped_driver(tmp_path / "ordinary", "green")
    _seed_killed_attempt(driver.run_dir, 2, "/vsdd-factory:drive")
    driver.turns.append(_turn(1, "feature", "feature", 1))
    driver.turns.append(_turn(2, "build", "recovered", 2))
    driver.recover_killed()
    turn = driver.turns[-1]
    assert turn["row"] == "recovered"
    assert turn["phase"] == "feature"
    assert driver.phase().name == "feature"


def test_recovery_on_brown_ingest_names_the_later_row(tmp_path):
    """co-final-product-269-C1-1, the shipped brown-ingest.toml: the feature
    row and the bugfix row both begin `/vsdd-factory:feature`. A killed
    attempt that typed the bugfix row's whole text -- its turn the
    recovered one run.py's own stamp left with the record's first phase,
    the record's last real turn in the feature phase -- is recovered as the
    bugfix row of the bugfix phase, never as the feature row, which is
    already done."""
    driver = _shipped_driver(tmp_path, "brown-ingest")
    _seed_killed_attempt(
        driver.run_dir, 2,
        "/vsdd-factory:feature spread([]) raises the message of max(), "
        "not the package's own intent=bug-fix")
    driver.turns.append(_turn(1, "feature", "feature", 1))
    driver.turns.append(_turn(2, "ingest", "recovered", 2))
    driver.recover_killed()
    turn = driver.turns[-1]
    assert turn["row"] == "bugfix"
    assert turn["phase"] == "bugfix"
    assert driver.phase().name == "bugfix"
    # the killed row is done now: the resume never types it a second time
    assert driver.next_open_row() is None


def test_recovery_on_brown_bare_names_the_second_row(tmp_path):
    """co-final-product-269-C1-1, the shipped brown-bare.toml: the bugfix
    row and the second row both begin `/vsdd-factory:feature`. A killed
    attempt with no entry and no turn, the record's last real turn in the
    bugfix phase, is recovered as the second row of the second phase."""
    driver = _shipped_driver(tmp_path, "brown-bare")
    _seed_killed_attempt(
        driver.run_dir, 2,
        "/vsdd-factory:feature label(0, \"kg\") should return \"0 kg\": "
        "a zero value is a value and is not left out intent=bug-fix")
    driver.turns.append(_turn(1, "bugfix", "bugfix", 1))
    driver.recover_killed()
    turn = driver.turns[-1]
    assert turn["row"] == "second"
    assert turn["phase"] == "second"
    assert driver.phase().name == "second"


def test_command_row_takes_no_done_row(tmp_path):
    """co-final-product-269-C1-1: the candidates are the opening rows not
    in `done_rows()` -- a prompt whose whole text names a row already done
    names no candidate, and the phase being played stands."""
    driver = _shipped_driver(tmp_path, "brown-ingest")
    prompt = ("/vsdd-factory:feature spread([]) raises the message of "
              "max(), not the package's own intent=bug-fix")
    _seed_killed_attempt(driver.run_dir, 2, prompt)
    driver.turns.append(_turn(1, "bugfix", "bugfix", 1))
    attempt_dir = driver.run_dir / "attempt-2"
    assert driver._command_row(attempt_dir, "bugfix", set()) == ("bugfix", "bugfix")
    assert driver._command_row(attempt_dir, "bugfix", {"bugfix"}) == ("", "bugfix")


#: The feature phase's opening row of the shipped green.toml, word for word
#: (ORCH-1569's play world: the person's request).
GREEN_FEATURE_PROMPT = ("/vsdd-factory:feature Set the project homepage in "
                        "pyproject.toml to https://example.org/tally "
                        "intent=enhancement")


def test_recovery_takes_only_folders_whose_session_started(tmp_path):
    """ORCH-1569, the report's worlds (b) and (c) on the shipped green.toml.
    (b) command.json and a pid: the session had started -- the folder is a
    turn that happened, its row and phase read from the command. (c)
    command.json and no pid: the driver died between the two writes -- no
    turn is invented for it, the record keeps its turns, and the resume has
    a row to type (the person's request is not swallowed by a turn that
    never happened)."""
    # (b) the session had started
    driver = _shipped_driver(tmp_path, "green")
    _seed_killed_attempt(driver.run_dir, 2, GREEN_FEATURE_PROMPT)
    driver.turns.append(_turn(1, "build", "setup", 1))
    driver.recover_killed()
    assert len(driver.turns) == 2
    assert driver.turns[-1]["row"] == "feature"
    assert driver.turns[-1]["phase"] == "feature"
    assert driver.turns[-1]["killed"] is True
    assert driver.phase().name == "feature"

    # (c) the session was never started: command.json alone
    resume = _shipped_driver(tmp_path / "world-c", "green")
    _seed_killed_attempt(resume.run_dir, 2, GREEN_FEATURE_PROMPT, started=False)
    resume.turns.append(_turn(1, "build", "setup", 1))
    resume.recover_killed()
    assert len(resume.turns) == 1  # no turn invented for the pid-less folder
    row = resume.next_open_row()
    assert row is not None  # the resume has a row to type
    assert row.id == "extended"  # the build phase's next undone opening row


def test_a_recovered_turn_of_a_session_never_started_stays_recovered(
        tmp_path, capsys):
    """co-final-product-315-C1-1, the second case of ORCH-1569's class: a
    turn the proofs' runner's own recovery made of a run.json entry whose
    session was never started -- killed true, exit_code null, and no
    ``attempt-<n>/pid`` -- is not named by its command on the resume. The
    turn stays ``recovered``, the feature row is not read done by it, and
    after the phase's advance the feature row is the one typed, with the
    driver's one line said for the attempt."""
    import tests.e2e.proofs.run as proof_run

    driver = _shipped_driver(tmp_path, "green")
    _seed_killed_attempt(driver.run_dir, 7, GREEN_FEATURE_PROMPT, started=False)
    (driver.run_dir / "run.json").write_text(json.dumps(
        {"tier": "cheap", "attempts": [
            {"n": 7, "session_id": "sess-killed", "exit_code": None,
             "killed": True, "seconds": 0.0, "cost_usd": 0.0,
             "agent_starts": 0}]}), encoding="utf-8")
    # the build phase done: one turn over each of its opening rows
    for n, row in enumerate(("setup", "extended", "offers", "brief",
                             "finish", "drive-open"), 1):
        driver.turns.append(_turn(n, "build", row, n))
    proof_run._recover(driver)
    assert driver.turns[-1]["row"] == "recovered"
    assert driver.turns[-1]["phase"] == "build"
    driver.recover_killed()
    turn = driver.turns[-1]
    assert turn["row"] == "recovered"  # not named by its command
    assert turn["phase"] == "build"  # the phase that was being played
    assert "feature" not in driver.done_rows()
    assert driver.next_open_row() is None  # every build row stands done
    assert driver.advance() == "feature"
    row = driver.next_open_row()
    assert row is not None and row.id == "feature"  # the request is typed
    line = capsys.readouterr().err
    assert "attempt-7" in line and "no pid" in line, line


# ---------------------------------------------------------------------------
# ORCH-632: the person's editor act of the proof driver.


def test_loader_takes_the_edit_row(tmp_path):
    """The loader reads an ``edit`` row: `<path>: <old> => <new>`, with
    `times` saying how many times the old text stands."""
    script = _edit_script(tmp_path, """  act = "edit"
  text = '.factory/factory.toml: mode = "pr" => mode = "local"'
  times = 2""")
    (row,) = [row for phase in script.phases for row in phase.open]
    assert row.act == "edit"
    assert row.times == 2
    assert SC.parse_edit(row.text) == {
        "path": ".factory/factory.toml", "old": 'mode = "pr"',
        "new": 'mode = "local"'}


def test_loader_refuses_the_edit_rows_bad_forms(tmp_path):
    """Bad forms are refused with a sentence: no arrow, a path that climbs
    out of the project, a file the act does not reach, an absolute path,
    `times` under 1, `times` beside another act, and an effect named where
    no request is typed."""
    rows = {
        "no arrow": """  act = "edit"
  text = ".factory/factory.toml: no arrow here\"""",
        "foreign file": """  act = "edit"
  text = "notes/tally.md: a => b\"""",
        "climbing path": """  act = "edit"
  text = "../outside.toml: a => b\"""",
        "absolute path": """  act = "edit"
  text = "/etc/passwd: a => b\"""",
        "times under one": """  act = "edit"
  text = '.factory/factory.toml: a => b'
  times = 0""",
        "times beside another act": """  act = "session"
  caps = "drive"
  times = 2""",
    }
    for name, row_block in rows.items():
        with pytest.raises(SC.ScriptError) as raised:
            _edit_script(tmp_path, row_block)
        sentence = str(raised.value)
        assert sentence, name


def test_editor_act_performs_the_persons_edit(tmp_path):
    """The driver performs the edit as the person's own hand: every
    occurrence replaced, the turn recorded with no attempt, and `times`
    honoured -- a row whose count the file does not meet is a stop
    ``terminal``, as a missing old text is."""
    driver = _driver(tmp_path, _edit_script(tmp_path, """  act = "edit"
  text = '.factory/factory.toml: mode = "pr" => mode = "local"'
  times = 2""").path.read_text(encoding="utf-8"), factory=True)
    (row,) = [row for phase in driver.script.phases for row in phase.open]
    turn = driver._edit_turn(row.text, row_id=row.id, times=row.times)
    body = (driver.project / ".factory" / "factory.toml").read_text(
        encoding="utf-8")
    assert 'mode = "local"' in body and 'mode = "pr"' not in body
    assert body.count('mode = "local"') == 2
    assert turn["act"] == "edit" and turn["attempt"] is None
    assert turn["exit_code"] == 0

    (driver.project / ".factory" / "factory.toml").write_text(
        FACTORY_BODY, encoding="utf-8")
    with pytest.raises(Stop) as short:
        driver._edit_turn(row.text, row_id=row.id, times=3)
    assert "stands 2 time(s)" in short.value.detail
    assert "the row says 3" in short.value.detail

    with pytest.raises(Stop) as missing:
        driver._edit_turn('.factory/factory.toml: no such line => x',
                          row_id=row.id)
    assert "stands 0 time(s)" in missing.value.detail


# ---------------------------------------------------------------------------
# co-final-product-269-C1-4: the edit act's guards are tested stops.

EDIT_ROW = """  act = "edit"
  text = '.factory/factory.toml: mode = "pr" => mode = "local"'"""


def _edit_driver(tmp_path: Path) -> Driver:
    return _driver(tmp_path,
                   _edit_script(tmp_path, EDIT_ROW).path.read_text(
                       encoding="utf-8"),
                   factory=True)


def test_edit_act_refuses_a_link_outside_the_project(tmp_path):
    """co-final-product-269-C1-4: `.factory/factory.toml` a symbolic link to
    a file outside the project -- the stop says the edit leaves the
    project."""
    driver = _edit_driver(tmp_path)
    factory_toml = driver.project / ".factory" / "factory.toml"
    outside = tmp_path / "outside.toml"
    outside.write_text(FACTORY_BODY, encoding="utf-8")
    factory_toml.unlink()
    factory_toml.symlink_to(outside)
    with pytest.raises(Stop) as stopped:
        driver._edit_turn(".factory/factory.toml: mode = \"pr\" => x",
                          row_id="members-delivery")
    assert "leaves the project" in stopped.value.detail


def test_edit_act_refuses_a_link_to_another_inner_file(tmp_path):
    """co-final-product-269-C1-4: the link's target resolves to another file
    inside the project -- the stop says the edit reaches the project's own
    resolved path, not the row's."""
    driver = _edit_driver(tmp_path)
    factory_toml = driver.project / ".factory" / "factory.toml"
    inner = driver.project / "other.toml"
    inner.write_text(FACTORY_BODY, encoding="utf-8")
    factory_toml.unlink()
    factory_toml.symlink_to(inner)
    with pytest.raises(Stop) as stopped:
        driver._edit_turn(".factory/factory.toml: mode = \"pr\" => x",
                          row_id="members-delivery")
    assert "not the project's" in stopped.value.detail


def test_edit_act_refuses_a_file_it_cannot_read(tmp_path):
    """co-final-product-269-C1-4: a file the act cannot read -- the stop
    names the reading and the path."""
    driver = _edit_driver(tmp_path)
    factory_toml = driver.project / ".factory" / "factory.toml"
    factory_toml.chmod(0o000)
    with pytest.raises(Stop) as stopped:
        driver._edit_turn(".factory/factory.toml: mode = \"pr\" => x",
                          row_id="members-delivery")
    assert "cannot read" in stopped.value.detail


def test_edit_act_refuses_a_file_it_cannot_write(tmp_path):
    """ORCH-1570: a file that can be read and not written (mode 444) is a
    stop ``terminal`` whose sentence names the writing -- no turn is
    appended to the record, and the file's bytes are unchanged."""
    driver = _edit_driver(tmp_path)
    factory_toml = driver.project / ".factory" / "factory.toml"
    before = factory_toml.read_bytes()
    factory_toml.chmod(0o444)
    turns_before = list(driver.turns)
    with pytest.raises(Stop) as stopped:
        driver._edit_turn(".factory/factory.toml: mode = \"pr\" => x",
                          row_id="members-delivery")
    assert "cannot write" in stopped.value.detail
    assert driver.turns == turns_before  # no turn of an edit that did not happen
    assert factory_toml.read_bytes() == before  # the file is unchanged


# ---------------------------------------------------------------------------
# co-final-product-269-C1-5: the entry fall-back is guarded.


def test_attempt_entry_reads_the_fall_back_quietly(tmp_path):
    """co-final-product-269-C1-5: `_attempt_entry`'s fall-back -- no entries
    given -- reads run.json through the quiet reader: a run.json that does
    not parse answers no entry and raises nothing."""
    from tests.e2e.probe import _attempt_entry

    run_dir = tmp_path / "run"
    attempt = run_dir / "attempt-1"
    attempt.mkdir(parents=True)
    (run_dir / "run.json").write_text('{"attempts": [', encoding="utf-8")
    assert _attempt_entry(run_dir, attempt, None) == {}
