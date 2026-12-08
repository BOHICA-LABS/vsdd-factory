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


def _seed_command_alone(run_dir: Path, n: int, prompt: str) -> None:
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
