"""Round co-final-product-315: the last close-out pass on the proofs'
instruments (ORCH-1569, ORCH-1570, ORCH-1606).

The cases with a home in a landed file the riders name stand in
tests/unit/test_co_final_product_269_round.py (the recovery's pid gate and
the editor act's write guard) and in tests/unit/test_e2e_probe.py (the
handlers' restore: the recording callers, the masked restores, the
finally's window); the round's own case with no home there stands here: the
one line the driver says for an attempt folder that holds the command alone
(ORCH-1569: ``command.json`` is written before the session is started and
``pid`` right behind it -- such a folder is no turn that happened, and the
resume types its row again).

SAFETY OF THIS FILE: no test here starts a real claude program -- the
driver is built on the shipped script over folders the test wrote itself;
and no test makes a real ``os.kill``/``os.killpg`` call: the recovery plays
on folders and dictionaries alone.
"""

from __future__ import annotations

import json
from pathlib import Path

from tests.e2e.proofs import script as SC
from tests.e2e.proofs.driver import Driver

#: The scripts are read under `next/tests`: a test file of this round builds
#: no path above the tree `next/`.
SCRIPTS = Path(__file__).resolve().parent.parent / "e2e" / "proofs" / "scripts"

#: The feature phase's opening row of the shipped green.toml, word for word.
GREEN_FEATURE_PROMPT = ("/vsdd-factory:feature Set the project homepage in "
                        "pyproject.toml to https://example.org/tally "
                        "intent=enhancement")

#: The sentence the recovery says, once, for a folder that holds the
#: command alone (the driver's own wording).
COMMAND_ALONE = "holds the command alone"


def _shipped_driver(tmp_path: Path, name: str) -> Driver:
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    return Driver(script=SC.load(SCRIPTS / f"{name}.toml"), run_dir=run_dir,
                  project=run_dir / "project")


def _seed_command_alone(run_dir: Path, n: int, prompt: str) -> Path:
    """ORCH-1569's world (c): the driver died between the write of
    command.json and the start of the session -- command.json stands, no
    pid, no stdout, and no entry in run.json."""
    attempt = run_dir / f"attempt-{n}"
    attempt.mkdir(parents=True, exist_ok=True)
    (attempt / "command.json").write_text(json.dumps({
        "argv": ["claude", "-p", prompt, "--plugin-dir", "plugin"],
        "cwd": str(run_dir / "project"),
        "claude_home": str(run_dir / "claude-home"),
        "removed_env": [],
    }), encoding="utf-8")
    return attempt


def _seed_started_attempt(run_dir: Path, n: int, prompt: str) -> Path:
    """The attempt folder of a session that was started and answered: the
    pid stands -- run_attempt writes it right behind the start -- over the
    command.json the seed wrote. An inert number: the recovery reads the
    file's presence, and no test of this file signals a process."""
    attempt = _seed_command_alone(run_dir, n, prompt)
    (attempt / "pid").write_text("4242", encoding="utf-8")
    return attempt


def _entry(n: int, exit_code) -> dict:
    """One run.json attempt entry, the shape the runner writes."""
    return {"n": n, "session_id": f"sess-{n}", "exit_code": exit_code,
            "killed": True, "seconds": 0.0, "cost_usd": 0.0,
            "agent_starts": 0}


def _turn(n: int, phase: str, row: str, attempt: int | None) -> dict:
    """One recorded turn, the shape the runner writes (the recovery reads
    `row`, `phase` and `attempt` of it)."""
    return {"n": n, "phase": phase, "row": row, "act": "session",
            "prompt": "", "into": "", "session_id": "", "attempt": attempt,
            "tools": "", "workflow": "", "decision": None, "exit_code": 0,
            "killed": False, "seconds": 0.0, "cost_usd": 0.0,
            "agent_starts": 0, "denials": 0, "refused_steps": 0, "runs": [],
            "origin": {}, "expect": "", "snapshot": 0}


#: The shipped green.toml's build phase, its opening rows in order (the
#: world of co-final-product-315-C1-1: every one of them stands done).
BUILD_ROWS = ("setup", "extended", "offers", "brief", "finish", "drive-open")


def _store_entries(run_dir: Path, entries: list) -> None:
    (run_dir / "run.json").write_text(
        json.dumps({"tier": "cheap", "attempts": entries}), encoding="utf-8")


def test_recovery_says_once_that_the_command_alone_is_no_turn(
        tmp_path, capsys):
    """ORCH-1569: the folder with command.json and no pid is no turn that
    happened -- and the driver says so in ONE line of its output: the line
    names the attempt and says its row is typed again by this resume."""
    driver = _shipped_driver(tmp_path, "green")
    _seed_command_alone(driver.run_dir, 2, GREEN_FEATURE_PROMPT)
    driver.recover_killed()
    said = [line for line in capsys.readouterr().err.splitlines()
            if COMMAND_ALONE in line]
    assert len(said) == 1, said
    assert "attempt-2" in said[0]
    assert "no pid, the session was never started" in said[0]
    assert "typed again" in said[0]


def test_the_recovered_turns_line_is_not_said_after_its_row_stands(
        tmp_path, capsys):
    """co-final-product-315-C2-2, the world the confirmation played on the
    shipped green.toml: the build phase done, attempt-7 holding the feature
    command and no pid, its entry killed with no exit code; run.py's
    _recover makes the recovered turn and the first recover_killed says the
    line for attempt-7 -- the wording of what was read. Then the feature
    row is typed again, as attempt-8 with a pid, and its turn is recorded:
    a second recover_killed says nothing for attempt-7, whose row stands
    done."""
    import tests.e2e.proofs.run as proof_run

    driver = _shipped_driver(tmp_path, "green")
    _seed_command_alone(driver.run_dir, 7, GREEN_FEATURE_PROMPT)
    _store_entries(driver.run_dir, [_entry(7, None)])
    for n, row in enumerate(BUILD_ROWS, 1):
        driver.turns.append(_turn(n, "build", row, n))
    proof_run._recover(driver)
    assert driver.turns[-1]["row"] == "recovered"
    driver.recover_killed()
    said = [line for line in capsys.readouterr().err.splitlines()
            if "attempt-7" in line]
    assert len(said) == 1, said
    assert "no pid, the session was never started" in said[0]
    assert "the turn stays recovered" in said[0]
    assert "command alone" not in said[0]

    # the feature row typed again, as attempt-8, with a pid and its turn
    _seed_started_attempt(driver.run_dir, 8, GREEN_FEATURE_PROMPT)
    _store_entries(driver.run_dir, [_entry(7, None),
                                    dict(_entry(8, 0), killed=False)])
    driver.turns.append(_turn(8, "feature", "feature", 8))
    driver.recover_killed()
    said = [line for line in capsys.readouterr().err.splitlines()
            if "attempt-7" in line]
    assert said == [], said


def test_the_command_alone_folder_says_nothing_once_its_row_stands(
        tmp_path, capsys):
    """co-final-product-315-C2-2, the second loop's instance of the same
    flaw: the folder that holds the command alone -- no pid, no entry --
    hears the line at the first resume; once the feature row is typed
    again, as attempt-8, a later resume says nothing for attempt-7."""
    driver = _shipped_driver(tmp_path, "green")
    _seed_command_alone(driver.run_dir, 7, GREEN_FEATURE_PROMPT)
    for n, row in enumerate(BUILD_ROWS, 1):
        driver.turns.append(_turn(n, "build", row, n))
    driver.recover_killed()
    said = [line for line in capsys.readouterr().err.splitlines()
            if "attempt-7" in line]
    assert len(said) == 1, said
    assert COMMAND_ALONE in said[0]

    _seed_started_attempt(driver.run_dir, 8, GREEN_FEATURE_PROMPT)
    _store_entries(driver.run_dir, [dict(_entry(8, 0), killed=False)])
    driver.turns.append(_turn(8, "feature", "feature", 8))
    driver.recover_killed()
    said = [line for line in capsys.readouterr().err.splitlines()
            if "attempt-7" in line]
    assert said == [], said


def test_an_entry_with_an_exit_code_was_started_and_ended(tmp_path, capsys):
    """ORCH-1751: an attempt whose run.json entry holds an exit code but no
    pid -- the session was started and ended in the instant of its start,
    before the pid was written -- is not said to have never started: the
    line names the start, the end and the code, and the feature row stands
    to be typed after the advance."""
    import tests.e2e.proofs.run as proof_run

    driver = _shipped_driver(tmp_path, "green")
    _seed_command_alone(driver.run_dir, 7, GREEN_FEATURE_PROMPT)
    _store_entries(driver.run_dir, [_entry(7, -15)])
    for n, row in enumerate(BUILD_ROWS, 1):
        driver.turns.append(_turn(n, "build", row, n))
    proof_run._recover(driver)
    driver.recover_killed()
    line = capsys.readouterr().err
    assert "attempt-7" in line, line
    assert "was started and ended" in line, line
    assert "(exit -15)" in line, line
    assert "never started" not in line, line
    assert driver.advance() == "feature"
    row = driver.next_open_row()
    assert row is not None and row.id == "feature"
