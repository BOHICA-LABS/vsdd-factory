"""A release at a hub of two, through the real survey and command (widen
wave-5 wf-release.md 7, cross test of ``hub-deliver``; RESOLUTIONS-hub.md
P11, on ``hub_run_project.release_hub``).

``release_hub(tmp_path, *, broken="") -> (root, cycle)``: a hub of ``api``
and ``web`` (at ``repos/web é``), a delivered story each, ``web``'s
depending on ``api``'s, the release approved at the hub head. Clean, the real
``survey release`` and ``vsdd release --run <id> --wait 120 --json``, laid
over ``release_scenario.mjs``'s ``clean`` through the dump's overlay form,
read ``done`` with M5 carrying each member's word and exactly one release
relay; with ``web``'s publish broken, the command answers ``ok`` false at
exit 1 with ``web:`` in its line, the closure's top level absent, and the
run, given the real answers with the real close of the failed run laid
beside them, ends ``blocked`` - a second real survey's answer, given with
its own real close, never ends ``done``. Skips until
``hub-deliver``'s ``release_hub`` and the registered ``release`` command are
on the tree.
"""

import json
import subprocess
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "release_scenario.mjs"


def _providers():
    from vsdd.cli import dispatch

    if ("release",) not in dispatch.commands():
        pytest.skip("release: the command release is not registered yet (wave-4 ORDER.md 6.1, row 11)")
    try:
        from tests.unit import hub_run_project

        if not hasattr(hub_run_project, "release_hub"):
            raise ImportError("release_hub")
    except ImportError:
        pytest.skip("hub-deliver: tests/unit/hub_run_project.py holds no release_hub (HS-6)")
    return hub_run_project


def _vsdd(root, *args):
    import os

    from tests.unit.story_ready import write_caller

    # the caller marker and its key, passed as VSDD_CALLER (WR-hub-deliver-F1-1),
    # as tests/cross/test_hub_state__wf_verify.py's helper does
    env = dict(os.environ, VSDD_CALLER=write_caller(root))
    proc = subprocess.run(
        [str(NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"), "-C", str(root), *args],
        capture_output=True, text=True, timeout=600, env=env,
    )
    return proc.returncode, proc.stdout


def _given_to_the_script(tmp_path, name, survey_answer, release_answer, close=None):
    """The real answers laid over ``clean`` through the dump's overlay form
    (P11): the survey's answer as the survey's, the command's as the one
    answer the release relay reads and, when given, the real close's answer
    as the whole close list - without it the stub close answers clean's
    ``done``, whatever became of the run (WR-wf-release-4)."""
    overlay = {"survey": survey_answer, "release": release_answer}
    if close is not None:
        overlay["close"] = list(close)
    overlay_file = tmp_path / f"overlay-{name}.json"
    overlay_file.write_text(json.dumps(overlay), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(SCENARIO), "dump", "clean", str(overlay_file)],
        capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, (proc.stdout, proc.stderr)
    return json.loads(proc.stdout)


def _release_relays(prompts):
    """The prompts whose last line relays ``vsdd release --run``: the close's
    ``checkpoint release --run`` holds that text too, so the count reads the
    command line alone and excludes the checkpoint (WR-wf-release-4)."""
    lines = [p.split("\n")[-1] for p in prompts]
    return [line for line in lines if " release --run " in line and "checkpoint release" not in line]


@pytest.mark.parametrize("broken", ["", "web"])
def test_release_at_a_hub(broken, tmp_path):
    hp = _providers()
    root, cycle = hp.release_hub(tmp_path, broken=broken)
    from vsdd.state.surveys.row_release import published

    code, out = _vsdd(root, "survey", "release", "--json")
    assert code == 0, out
    answer = json.loads(out)
    code2, out2 = _vsdd(root, "release", "--run", answer["run_id"], "--wait", "120", "--json")
    released = json.loads(out2)

    if not broken:
        assert code2 == 0, out2
        assert released["state"] == "published"
        words_version, words_tag = released["version"], released["tag"]
        assert words_version and words_tag
        assert published(root, cycle) == (words_version, words_tag)

        # P11, clean: done, M5 with each member's word, one release relay.
        dumped = _given_to_the_script(tmp_path, "clean", answer, released)
        assert dumped["error"] is None, dumped["error"]
        assert dumped["result"]["status"] == "done"
        assert dumped["result"]["summary"] == (
            f"Release {words_version} is published (tag {words_tag}). The retrospective is written."
        )
        assert len(_release_relays(dumped["prompts"])) == 1, dumped["prompts"]
        for member in ("api-", "web-"):
            assert member in dumped["result"]["summary"], dumped["result"]["summary"]
    else:
        # P4: a member that fails ends the call with ok false, exit 1, its
        # line '<name>: <the member's line>'; the top level is not written.
        assert code2 == 1, out2
        assert released["ok"] is False
        assert "web:" in released["error"]
        assert published(root, cycle) == ("", "")

        # P11, broken: the real close of the failed run, laid over clean
        # beside the other two answers: the run does not read done — the
        # close of an unreleased cycle answers `partial` (the frame's word,
        # the member's line in its error) — and the member's line stands in
        # the run's summary.
        code_c, out_c = _vsdd(root, "checkpoint", "release", "--run", answer["run_id"], "--json")
        closed = json.loads(out_c)
        assert closed["status"] == "partial", closed
        assert "not released" in closed["error"], closed
        dumped = _given_to_the_script(tmp_path, "broken", answer, released, close=[closed])
        assert dumped["error"] is None, dumped["error"]
        assert dumped["result"]["status"] == "partial", dumped["result"]
        assert "web:" in dumped["result"]["summary"]

        # A second real survey's answer never ends done: the partial release
        # moved the member's head, so the approval reads stale and the survey
        # refuses naming verify (P2, M-APPROVE, "a survey names verify");
        # laid over clean it ends blocked, whatever close stands beside it.
        code3, out3 = _vsdd(root, "survey", "release", "--json")
        second = json.loads(out3)
        assert second["ok"] is False, second
        assert "stale" in second["error"], second
        again = _given_to_the_script(tmp_path, "again", second, released)
        assert again["result"]["status"] == "blocked", again["result"]
        assert "stale" in again["result"]["summary"], again["result"]["summary"]
