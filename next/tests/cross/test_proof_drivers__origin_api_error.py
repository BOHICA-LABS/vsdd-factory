"""The seam with ``origin-proof`` on ORCH-370: the whole of a proof's run
whose first session the platform ended on a server error before its first
model answer. This unit's part -- the stop ``api_error`` at the first such
session, its exit, its resume line, the same row played again by the next
call -- is held by ``tests/unit/test_proof_drivers_cmd.py`` and
``..._driver.py``. Here the run reads ``passed`` and ``done`` once a later
session of the same row holds, which stands only when ``origin_driver``
answers ``unmeasured``, ``api_error`` for such a session (origin-proof's
parts 1 and 2 of the rider): until then this test skips, naming the unit
and ORCH-370. Where the fold's signature holds ``result`` and the probe's
answer is anything else, the test fails -- a changed shape can no longer
hide behind the skip."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.e2e.proofs import record as RC
from tests.e2e.proofs import run as run_module

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit.proof_drivers_world import claude_stand_ins_on_path  # noqa: F401

CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]

SCRIPT = """
proof = "exit"
recipe = "empty"
max_turns = 12

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["condition=ready"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "begin the shipped launch"
  workflow = "story"
  caps = "w"
"""

DEAD_ENTRY = {
    "match": "begin the shipped launch",
    "acts": [],
    "result": {"subtype": "success", "is_error": False, "num_turns": 0,
               "total_cost_usd": 0.0, "session_id": "s-dead",
               "terminal_reason": "api_error"},
}

SHIP_ENTRY = {
    "match": "begin the shipped launch",
    "acts": [{"init": ["--fresh"]}, {"world": {"plugin_script": True}}],
    "result": {"subtype": "success", "is_error": False, "num_turns": 1,
               "total_cost_usd": 0.1, "session_id": "s-ship"},
}


def _origin_seam() -> tuple[str, str]:
    """The seam's word, from the fold's own answers. One of three words,
    read by the test: ``run`` when the fold answers ``unmeasured``,
    ``api_error`` to the probe -- the call origin-proof's sealed ``after``
    takes, the session's own ``result`` object; ``skip`` when the fold's
    signature holds no ``result`` at all (origin-proof's part of the seam
    is absent from the tree); ``fail`` with the fold's answer when the
    signature holds it and the answer is anything else -- a changed shape
    can no longer hide behind the skip."""
    import inspect

    from tests.e2e import origin_driver

    if "result" not in inspect.signature(origin_driver.after).parameters:
        return "skip", ""
    reference = origin_driver.Reference(plugin=Path("."), digests={}, problem="")
    verdict = origin_driver.after(
        reference, [], killed=False, expects_run=True,
        result={"terminal_reason": "api_error", "is_error": True})
    if isinstance(verdict, dict) and str(verdict.get("state")) == "unmeasured" \
            and str(verdict.get("reason")) == "api_error":
        return "run", ""
    return "fail", json.dumps(verdict, sort_keys=True, default=str)


def _seam_gate() -> None:
    """The word the seam test reads, spoken. ``skip`` with the reason it
    has today when the provider is absent from the tree, ``fail`` with the
    fold's answer when a changed shape answers instead, and a quiet return
    when the word is ``run`` -- the run then holds the seam itself."""
    word, answer = _origin_seam()
    if word == "skip":
        pytest.skip(
            "origin-proof: origin_driver does not yet answer unmeasured, "
            "api_error for a session the platform ended on a server error "
            "(ORCH-370)"
        )
    if word == "fail":
        pytest.fail(
            "origin-proof: origin_driver.after takes result and answered "
            "not unmeasured, api_error: " + answer
        )


def test_the_run_passes_after_a_server_error_session(tmp_path, monkeypatch):
    _seam_gate()
    from tests.unit.proof_drivers_world import write_wrapper

    script = tmp_path / "exit.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = write_wrapper(tmp_path)
    run_dir = tmp_path / "run"
    world = tmp_path / "world.json"

    def run_with(entries: list) -> subprocess.CompletedProcess:
        world.write_text(json.dumps({"entries": entries, "taken": []}),
                         encoding="utf-8")
        env = dict(os.environ)
        env.update({"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                    "PYTHONDONTWRITEBYTECODE": "1"})
        return subprocess.run(
            CMD + [str(script), "--dir", str(run_dir), "--claude", str(wrapper),
                   "--claude-home", str(home)],
            cwd=run_module.NEXT, capture_output=True, text=True, env=env,
            timeout=600)

    first = run_with([DEAD_ENTRY])
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "api_error", (
        first.stdout + first.stderr + json.dumps(record["stop"]))
    assert first.returncode == 1
    # the resume plays the same row; the later session holds, and the whole
    # reads done and passed: the platform's server error sunk nothing
    second = run_with([SHIP_ENTRY])
    record = RC.read(run_dir)
    rows = [turn["row"] for turn in record["turns"]]
    assert rows[:2] == ["start", "start"], rows
    assert record["state"] == "done", second.stdout + second.stderr
    assert record["origin"]["state"] == "passed", record["origin"]
    assert second.returncode == 0, second.stdout + second.stderr


# The three words, held on stand-in folds so they hold on this unit's own
# tree, whose real fold is origin-proof's builder's (its ``after`` takes
# no ``result``); the fourth test holds what the gate says when the word
# is ``fail``, and that it is not a skip in disguise.


def test_the_helper_runs_on_a_sealed_fold_that_answers_api_error(monkeypatch):
    """The sealed signature answers ``unmeasured``, ``api_error`` for the
    session whose ``result`` the probe gives: the word is ``run``."""
    from tests.e2e import origin_driver

    def sealed(reference, records, *, killed, expects_run, result=None):
        assert killed is False and expects_run is True
        if isinstance(result, dict) and result.get("terminal_reason") == "api_error" \
                and result.get("is_error"):
            return {"state": "unmeasured", "reason": "api_error",
                    "records": [], "text": ""}
        return {"state": "passed", "reason": "held", "records": [], "text": ""}

    monkeypatch.setattr(origin_driver, "after", sealed)
    assert _origin_seam() == ("run", "")


def test_the_helper_fails_when_a_result_fold_answers_otherwise(monkeypatch):
    """The signature holds ``result`` and the answer is anything else: the
    word is ``fail``, the fold's answer travelling in the message."""
    from tests.e2e import origin_driver

    def sealed(reference, records, *, killed, expects_run, result=None):
        return {"state": "failed", "reason": "no_record", "records": [],
                "text": "the session started no workflow: no run record"}

    monkeypatch.setattr(origin_driver, "after", sealed)
    word, answer = _origin_seam()
    assert word == "fail", (word, answer)
    assert "no_record" in answer and "no run record" in answer


def test_the_helper_skips_when_the_fold_takes_no_result(monkeypatch):
    """The builder's signature, no ``result``: the word is ``skip`` -- the
    provider is absent, and the test skips with its reason."""
    from tests.e2e import origin_driver

    def builder(reference, records, *, killed, expects_run):
        return {"state": "passed", "reason": "held", "records": [], "text": ""}

    monkeypatch.setattr(origin_driver, "after", builder)
    assert _origin_seam() == ("skip", "")
    with pytest.raises(pytest.skip.Exception) as caught:
        _seam_gate()
    assert "origin-proof" in str(caught.value) and "ORCH-370" in str(caught.value)


def test_the_gate_fails_when_a_result_fold_answers_otherwise(monkeypatch):
    """The gate speaks ``fail`` -- and only ``fail`` -- when the fold's
    signature holds ``result`` and the answer is anything else: a changed
    shape cannot come back behind the gate's skip. Held as the exception's
    kind, so that a gate turned skip reads as a broken guard, not as a
    skip of this test."""
    from tests.e2e import origin_driver

    def sealed(reference, records, *, killed, expects_run, result=None):
        return {"state": "failed", "reason": "no_record", "records": [],
                "text": "the session started no workflow: no run record"}

    monkeypatch.setattr(origin_driver, "after", sealed)
    with pytest.raises((pytest.fail.Exception, pytest.skip.Exception)) as caught:
        _seam_gate()
    assert "no_record" in str(caught.value)
    assert isinstance(caught.value, pytest.fail.Exception), caught.value


def _gate_fold_run(reference, records, *, killed, expects_run, result=None):
    """The sealed signature: the probe's api_error question answered
    ``unmeasured``, ``api_error`` -- the word ``run``."""
    assert killed is False and expects_run is True
    if isinstance(result, dict) and result.get("terminal_reason") == "api_error" \
            and result.get("is_error"):
        return {"state": "unmeasured", "reason": "api_error",
                "records": [], "text": ""}
    return {"state": "passed", "reason": "held", "records": [], "text": ""}


def _gate_fold_fail(reference, records, *, killed, expects_run, result=None):
    """The sealed signature answering anything else: the word ``fail``."""
    return {"state": "failed", "reason": "no_record", "records": [],
            "text": "the session started no workflow: no run record"}


def _gate_fold_skip(reference, records, *, killed, expects_run):
    """The builder's signature, no ``result``: the word ``skip``."""
    return {"state": "passed", "reason": "held", "records": [], "text": ""}


# The gate over all three words under one rule, a parametrized trio on the
# same stand-in folds: each case calls the gate and reads the kind it
# caught -- none, Failed, Skipped -- out of the exception itself, so that
# no case can pass as a skip of the test that holds it.


@pytest.mark.parametrize(
    "fold,kind,words",
    [
        pytest.param(_gate_fold_run, None, (), id="run"),
        pytest.param(_gate_fold_fail, pytest.fail.Exception, ("no_record",),
                     id="fail"),
        pytest.param(_gate_fold_skip, pytest.skip.Exception,
                     ("origin-proof", "ORCH-370"), id="skip"),
    ],
)
def test_the_gate_speaks_every_word_of_the_seam(monkeypatch, fold, kind, words):
    """The gate's quiet return on ``run`` is held beside its ``fail`` and
    its ``skip``: a gate turned skip in the run case skips the real seam
    test on every tree -- ORCH-513's own symptom, with every test green --
    and the run case reads red instead."""
    from tests.e2e import origin_driver

    monkeypatch.setattr(origin_driver, "after", fold)
    caught = None
    try:
        _seam_gate()
    except BaseException as exc:  # the gate's Outcomes are BaseExceptions
        caught = exc
    if kind is None:
        assert caught is None, caught
    else:
        assert isinstance(caught, kind), caught
    for word in words:
        assert word in str(caught), (word, caught)
