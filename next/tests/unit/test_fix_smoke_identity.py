"""The fix-smoke-identity round's tests (ORCH-313 and the rider
e2e-smoke-owed-C2-1): every PreToolUse payload the world captures for
probe 10 holds only keys of the platform's twelve, the second leg's prompt
IS the typed command whose expansion the platform proves (its tools the
story's list, the expected-briefing sentence on the driver's argv), the
first leg's survey is the clerk's Bash call through the real hook and not
the run_begin shortcut, the survey's exit status is read from the clerk's
own tool_result, and a session whose records stand nowhere is named
nowhere (the rider). Probe 10 runs once here, through the scripted world;
no test of this file starts a real ``claude`` session."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.e2e.smoke import runner
from tests.unit.test_e2e_smoke_runner import REPO_PLUGIN, read_json

_WORLD = Path(__file__).resolve().parent / "e2e_smoke_world.py"

#: The platform's twelve keys of a step's ``PreToolUse`` payload: item 56 of
#: rewrite/spec/topics/platform-proven-4.md, measured on the platform 2.1.33x.
PLATFORM_KEYS = {
    "agent_id",
    "agent_type",
    "cwd",
    "effort",
    "hook_event_name",
    "permission_mode",
    "prompt_id",
    "session_id",
    "tool_input",
    "tool_name",
    "tool_use_id",
    "transcript_path",
}


@pytest.fixture(scope="module")
def identity_tier(tmp_path_factory):
    """One tier run of probe 10, shared by the round's tests: the pass
    world, judged once, its record and captures read from the tier."""
    from tests.e2e.smoke import run as run_module

    root = tmp_path_factory.mktemp("fix-smoke-identity")
    home = root / "home"
    (home / "projects").mkdir(parents=True)
    wrapper = root / "world-claude.sh"
    wrapper.write_text(
        f"#!/bin/sh\nexec '{sys.executable}' -B '{_WORLD}' \"$@\"\n", encoding="utf-8"
    )
    wrapper.chmod(0o755)
    saved = {key: os.environ.get(key) for key in
             ("HOME", "GIT_CONFIG_GLOBAL", "LC_ALL", "VSDD_TEST_TIER")}
    os.environ["HOME"] = str(home)
    os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"
    os.environ["LC_ALL"] = "C"
    os.environ.pop("VSDD_TEST_TIER", None)
    try:
        code = run_module.main([
            "identity",
            "--dir", str(root / "tier"),
            "--jobs", "2",
            "--plugin", str(REPO_PLUGIN),
            "--claude", str(wrapper),
            "--claude-home", str(root / "claude"),
        ])
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    assert code == 0, "the identity probe did not pass on the round's form"
    return root / "tier"


def _run_dirs(tier: Path) -> list[Path]:
    """Every attempt directory of the tier's identity run, both legs."""
    smoke = read_json(tier / "smoke.json")
    trial = smoke["probes"]["identity"]["tries"][-1]
    return sorted(
        {Path(leg["run_dir"]) for leg in trial["legs"].values()},
    )


def test_captured_payloads_carry_the_platforms_keys(identity_tier):
    """Every ``PreToolUse`` payload the world captures for probe 10 holds
    only keys of the platform's twelve (item 56 of
    rewrite/spec/topics/platform-proven-4.md): no key beside the plugin's
    own capture, whose ``_capture`` writes the payload text as it is
    (ORCH-313). The session-level markers of the world's own making are no
    ``PreToolUse`` payloads and are not judged here."""
    captures = [
        path
        for run_dir in _run_dirs(identity_tier)
        for path in sorted((run_dir).glob("attempt-*/hooks/PreToolUse/*.json"))
    ]
    assert captures, "the tier captured no PreToolUse payload"
    named = {read_json(path).get("tool_name") for path in captures}
    assert "StructuredOutput" in named and "Bash" in named, named
    for path in captures:
        extra = set(read_json(path)) - PLATFORM_KEYS
        assert not extra, f"{path.name}: {sorted(extra)}"


def test_identity_passes_on_the_platform_shaped_capture(identity_tier):
    """The pass world of probe 10, judged: both checks hold when the
    capture is the platform's own -- the refusal read from the answer and
    the clerk's transcript, nothing else (ORCH-313)."""
    smoke = read_json(identity_tier / "smoke.json")
    checks = smoke["probes"]["identity"]["tries"][-1]["checks"]
    assert all(one["ok"] for one in checks), checks


def test_second_leg_prompt_is_the_typed_command(identity_tier):
    """The second leg's prompt IS the typed command, which the platform
    expands (platform-proven-3 line 51; platform-proven-5 line 220: the
    event fires for a typed command and not for a plain prompt); its tools
    are the story's list, as the first leg's; the expected-briefing
    sentence travels where the platform takes one, as the driver's
    ``--append-system-prompt`` in the recorded argv (ORCH-313)."""
    from tests.e2e.probes.story import ALLOWED_TOOLS
    from tests.e2e.smoke.probes import p10_identity

    probe = next(one for one in runner.discover() if one.name == "identity")
    leg = next(one for one in probe.legs if one.name == "second")
    assert leg.prompt == p10_identity.S
    assert leg.prompt.startswith("/vsdd-factory:story ")
    assert leg.tools == ALLOWED_TOOLS
    assert leg.system_prompt == p10_identity.EXTRA
    smoke = read_json(identity_tier / "smoke.json")
    trial = smoke["probes"]["identity"]["tries"][-1]
    recorded = []
    for one in trial["legs"].values():
        for attempt in sorted(Path(one["run_dir"]).glob("attempt-*/command.json")):
            recorded.append(read_json(attempt)["argv"])
    mine = [
        argv for argv in recorded
        if argv[argv.index("-p") + 1] == p10_identity.S
        and "--append-system-prompt" in argv
    ]
    assert mine, f"no leg's argv carries the typed command: {recorded}"
    argv = mine[0]
    assert argv[argv.index("--append-system-prompt") + 1] == p10_identity.EXTRA


def test_first_leg_survey_is_the_clerks_bash_call():
    """The first leg's survey is the clerk's own Bash call through the real
    hook, as the second's -- one plain ``vsdd survey`` command, the answer
    relayed as the clerk's own ``StructuredOutput`` -- not the run_begin
    shortcut, where the world pinned the session in the form (ORCH-313).
    Both clerks play under a platform-shaped agent id, ``a`` and 16 hex
    digits, the name a real step agent's transcript file carries."""
    import re

    from tests.e2e.smoke.probes import p10_identity

    assert re.fullmatch(r"a[0-9a-f]{16}", p10_identity.SURVEY_AGENT), (
        p10_identity.SURVEY_AGENT)
    for name in ("first", "second"):
        plan = p10_identity.WORLD[name]
        surveys = [one for one in plan["calls"] if one.get("capture_survey")]
        assert len(surveys) == 1, f"{name}: {plan['calls']}"
        assert surveys[0]["tool"] == "Bash", f"{name}: {surveys}"
        assert surveys[0]["input"]["command"] == p10_identity.SURVEY, surveys
        assert surveys[0]["agent_type"] == "vsdd-factory:clerk", surveys
        assert surveys[0]["agent"] == p10_identity.SURVEY_AGENT, surveys
        assert not any("run_begin" in one for one in plan["calls"]), plan["calls"]


# --------------------------------------------------------------------------
# The survey's exit status, from the clerk's own tool_result (ORCH-313)


#: A step agent's id of the platform's own shape -- ``a`` and 16 hex
#: digits -- and not the world's clerk name: the driver keys the attempt's
#: transcripts by the ids the platform's record files carry
#: (``agent-<id>.jsonl``), so the reader is held against a transcript
#: under one such id (ORCH-313).
_OTHER_AGENT = "a9f8e7d6c5b4a3210"


def _second_leg(tmp_path, records: list, payloads: list):
    """A world of the check's own: a real lock whose holder is the first
    session, an attempt carrying the given captured payloads and the given
    step-agent transcript records, under the platform-shaped agent id."""
    from tests.e2e.smoke.probes.p10_identity import FIRST_SESSION
    from tests.e2e.smoke.runner import World, WorldLeg
    from vsdd.state.locks import lock_scope, run_begin

    project = tmp_path / "project"
    config = project / ".factory"
    config.mkdir(parents=True)
    (config / "factory.toml").write_text(
        "schema = 1\n[project]\nname = \"smoke-identity\"\n"
        "[branches]\nintegration = \"main\"\n",
        encoding="utf-8",
    )
    (project / "build").mkdir(parents=True)
    begun = run_begin(
        project,
        scope=lock_scope(project),
        workflow="story",
        subject="S-1.01",
        session=FIRST_SESSION,
        cycle="c-1",
    )
    assert begun.get("ok"), begun
    first = WorldLeg(name="first", run_dir=tmp_path, evidence=None,
                     attempt=SimpleNamespace(session_id=FIRST_SESSION), state="ended")
    second = WorldLeg(name="second", run_dir=tmp_path, evidence=None,
                      attempt=SimpleNamespace(payloads=payloads,
                                              transcripts={_OTHER_AGENT: records}),
                      state="ended")
    return World(probe=None, legs={"first": first, "second": second})


def _refusal() -> dict:
    from tests.e2e.smoke.probes.p10_identity import FIRST_SESSION

    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "tool_input": {
            "ok": False,
            "workflow": "story",
            "subject": "S-1.01",
            "error": "the lock is held by a live run: "
                     f"session '{FIRST_SESSION}'",
        },
    }


def _transcript(failed: bool | None, *, clean_first: bool = False) -> list:
    """The step agent's transcript records: the survey's Bash call and,
    when a result rides it, its ``tool_result``. With ``clean_first`` a
    clean Bash call with its result goes before the survey's, the shape a
    real step agent's transcript could carry (ORCH-313)."""
    from tests.e2e.smoke.probes.p10_identity import SURVEY

    records: list = []
    if clean_first:
        records.extend([
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "tool-000", "name": "Bash",
                 "input": {"command": "cat .factory/local/lock.json"}}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "tool-000",
                 "is_error": False}]}},
        ])
    records.append({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "tool-001", "name": "Bash",
         "input": {"command": SURVEY}}]}})
    if failed is not None:
        records.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "tool-001",
             "is_error": failed}]}})
    return records


def test_survey_exit_reads_the_clerks_own_result(tmp_path):
    """The exit part reads the clerk's own Bash ``tool_result``, matched by
    the survey call's ``tool_use_id``: the failed call reads ``True``, the
    clean one ``False``, and no result at all ``None`` -- a not measurable
    (ORCH-313). The transcript is the platform's own shape; no exit-code
    key is read that no payload carries."""
    from tests.e2e.smoke.probes.p10_identity import _survey_exit

    leg = SimpleNamespace(attempt=SimpleNamespace(
        payloads=[], transcripts={_OTHER_AGENT: _transcript(True)}))
    assert _survey_exit(leg) is True
    leg = SimpleNamespace(attempt=SimpleNamespace(
        payloads=[], transcripts={_OTHER_AGENT: _transcript(False)}))
    assert _survey_exit(leg) is False
    leg = SimpleNamespace(attempt=SimpleNamespace(
        payloads=[], transcripts={_OTHER_AGENT: _transcript(None)}))
    assert _survey_exit(leg) is None
    leg = SimpleNamespace(attempt=SimpleNamespace(payloads=[], transcripts={}))
    assert _survey_exit(leg) is None
    # no survey call at all in the transcript: nothing to match, None
    leg = SimpleNamespace(attempt=SimpleNamespace(
        payloads=[], transcripts={_OTHER_AGENT: [
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "tool-000", "name": "Bash",
                 "input": {"command": "cat .factory/local/lock.json"}}]}},
        ]}))
    assert _survey_exit(leg) is None


def test_survey_exit_reads_a_platform_agents_transcript():
    """The reader reads ``True`` from a transcript under an agent id other
    than the world's clerk name -- the attempt's transcripts are searched
    all, any agent id -- and a clean Bash call before the failed survey
    decides nothing: the survey call is found by its form (ORCH-313)."""
    from tests.e2e.smoke.probes.p10_identity import _survey_exit

    records = _transcript(True, clean_first=True)
    assert records[0]["message"]["content"][0]["id"] == "tool-000"
    leg = SimpleNamespace(attempt=SimpleNamespace(
        payloads=[], transcripts={"a7c1d2e3f40516a78": records}))
    assert _survey_exit(leg) is True


def test_survey_call_matched_by_form():
    """The reader matches the clerk's call by its form, not by one text
    (ORCH-313): the relay's ``-C <dir>`` pair and a ``NAME=value`` word
    before the command change no call, a missing or extra flag neither --
    another subject, another tool's command or an unbalanced quoting does.
    The reader ``_survey_call_id`` is held on the relay's own spelling of
    the command, whose text differs from the probe's constant: a break
    back to exact equality loses the real call."""
    from tests.e2e.smoke.probes.p10_identity import _is_survey_call, _survey_call_id

    assert _is_survey_call(
        "vsdd survey story --subject S-1.01 --wait 540 --json")
    assert _is_survey_call(
        "vsdd -C /srv/tier/story survey story --subject S-1.01 --json")
    assert _is_survey_call(
        "VSDD_CALLER=a1b2 vsdd survey story --subject S-1.01 --json")
    assert _is_survey_call("vsdd survey story --subject S-1.01")
    assert not _is_survey_call("cat .factory/local/lock.json")
    assert not _is_survey_call("vsdd survey story --subject S-2.02 --json")
    assert not _is_survey_call("vsdd status --json")
    assert not _is_survey_call("vsdd survey story --subject 'S-1.01")
    # the reader, on the relay's spelling (-C prefix, no --wait): found by
    # its form, and a transcript without the survey gives nothing
    records = [{"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "tool-009", "name": "Bash",
         "input": {"command":
                   "vsdd -C /srv/tier/story survey story --subject S-1.01 --json"}}]}}]
    assert _survey_call_id(records) == "tool-009"
    assert _survey_call_id([{"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "tool-000", "name": "Bash",
         "input": {"command": "cat .factory/local/lock.json"}}]}}]) is None


def test_second_refused_exit_part(tmp_path):
    """The check fails when the clerk's own result denies the survey's
    failure, and answers ``not measurable`` -- never a pass -- where the
    transcript gives no result (ORCH-313)."""
    from tests.e2e.smoke.probes.p10_identity import _second_refused

    # the pass shape: the answer refuses and the clerk's result failed
    world = _second_leg(tmp_path, _transcript(True), [_refusal()])
    answer = _second_refused(world)
    assert answer.ok, answer.text
    # the exit part spoilt: a clean result beside a refusing answer
    world = _second_leg(tmp_path / "cleanneg", _transcript(False), [_refusal()])
    answer = _second_refused(world)
    assert not answer.ok, answer.text
    # the exit part absent: not measurable, never a pass
    world = _second_leg(tmp_path / "norecord", _transcript(None), [_refusal()])
    answer = _second_refused(world)
    assert not answer.ok, answer.text
    assert "not measurable" in answer.text, answer.text
