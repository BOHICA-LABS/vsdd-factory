"""The stop check (plan wave-1 walls-read.md 7, T24 to T26; D10): the final
message of a dispatched holdout-reader carries no scenario text to the main
session. The full registry runs here beside the lifecycle row, whose stop
work stands still while a Block stands."""

from __future__ import annotations

import json

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "read-walls")
LIFECYCLE = next(entry for entry in registry.RULES if entry.id == "lifecycle-log")

SCENARIO = (
    "The attacker signs in with a stolen token and reads the billing ledger "
    "of every tenant without a trace.\n"
)
_QUOTE = "The attacker signs in with a stolen token"
_PARAPHRASE = "The scenario reads coherently; I recommend keeping it as written."


def make(tmp_path):
    project = helpers.make_project(tmp_path)
    holdout = project / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)
    (holdout / "HS-001.md").write_text(SCENARIO, encoding="utf-8")
    return project


def stop_payload(project, message, *, agent="vsdd-factory:product-owner", **changes):
    transcript_rel = changes.pop("transcript_name", "po.jsonl")
    transcript = project / ".factory" / "local" / "transcripts" / transcript_rel
    payload = {
        "hook_event_name": "SubagentStop",
        "session_id": "sess_stop",
        "agent_type": agent,
        "agent_id": "agt_po01",
        "cwd": str(project),
    }
    if message is not None:
        payload["last_assistant_message"] = message
    payload["agent_transcript_path"] = str(transcript)
    if message == "TRANSCRIPT":
        payload.pop("last_assistant_message")
        _write_transcript(transcript, _QUOTE + " and more")
    if message == "PARAPHRASE_TRANSCRIPT":
        payload.pop("last_assistant_message")
        _write_transcript(transcript, _PARAPHRASE)
    if message == "EMPTY_TRANSCRIPT":
        payload.pop("last_assistant_message")
        transcript.parent.mkdir(parents=True, exist_ok=True)
        transcript.write_text("", encoding="utf-8")
    payload.update(changes)
    return payload


def _write_transcript(transcript, text):
    transcript.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        {"type": "user", "message": {"role": "user", "content": "read it"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "text", "text": text},
            ]},
        },
    ]
    transcript.write_text(
        "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
    )


def fire(project, payload, entries=(ROW,)):
    env = base_env(project)
    env["VSDD_EVENTS_DIR"] = str(project / ".factory" / "local" / "events")
    env.setdefault("CLAUDE_PLUGIN_ROOT", str(helpers.PLUGIN))
    return helpers.run_hook(payload, "notify", entries=entries, env=env)


def read_logged_events(project):
    """The events of the directory the hook names: ``.factory/local/events``
    (finding WR-walls-read-4: the reader looked beside it, at
    ``<project>/events``, and read nothing)."""
    day = sorted((project / ".factory" / "local" / "events").glob("*.jsonl"))
    if not day:
        return []
    return [json.loads(line) for line in day[-1].read_text().splitlines() if line.strip()]


def test_stop_refuses_a_quote(tmp_path):
    """T24: X10 twice — `stop_hook_active` changes nothing; W9's paraphrase
    passes; the block names no scenario word; through the launcher it exits 2;
    a passing stop logs `agent.stop`, a blocked one logs none, and the
    lifecycle row stood down."""
    project = make(tmp_path)
    code, _out, err = fire(project, stop_payload(project, f"{_QUOTE} and so on."))
    assert code == 10, err
    assert "read-walls/quotes_scenario" in err, err
    for word in ("attacker", "billing", "tenant"):
        assert word not in err, (word, err)
    # the second try, `stop_hook_active` true: refused again
    again = stop_payload(project, f"{_QUOTE} and so on.", stop_hook_active=True)
    code, _out, err = fire(project, again)
    assert code == 10, err
    assert "read-walls/quotes_scenario" in err, err
    # the paraphrase passes
    code, _out, err = fire(project, stop_payload(project, _PARAPHRASE))
    assert code == 0, err
    # through the launcher: exit 2 in notify mode
    from tests.hooks._helpers import INTERPRETERS

    launch_sh = helpers.PLUGIN / "py" / "launch.sh"
    payload_text = json.dumps(stop_payload(project, f"{_QUOTE} and so on."))
    for interpreter in INTERPRETERS.values():
        result = helpers.launch(
            interpreter, launch_sh, ["hook", "notify"], project,
            stdin_text=payload_text,
            env={"VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events")},
        )
        assert result.returncode == 2, (interpreter, result.stderr)
    # with the lifecycle row in the entries, a passing stop logs agent.stop
    # into the events directory the hook names
    code, _out, err = fire(project, stop_payload(project, _PARAPHRASE), entries=(ROW, LIFECYCLE))
    assert code == 0, err
    before = [event for event in read_logged_events(project) if event.get("type") == "agent.stop"]
    assert before, read_logged_events(project)
    # and a blocked stop logs no agent.stop beside the ones already there
    code, _out, err = fire(project, stop_payload(project, f"{_QUOTE} and so on."), entries=(ROW, LIFECYCLE))
    assert code == 10, err
    after = [event for event in read_logged_events(project) if event.get("type") == "agent.stop"]
    assert len(after) == len(before), (before, after)


def test_stop_cannot_measure(tmp_path):
    """T25: no message key — a quoting transcript is a quote, a paraphrase
    transcript passes; neither source, no assistant text, a non-string, an
    unreadable holdout file: `final_message_unreadable`."""
    project = make(tmp_path)
    quoting = stop_payload(project, "TRANSCRIPT")
    code, _out, err = fire(project, quoting)
    assert code == 10, err
    assert "read-walls/quotes_scenario" in err, err
    # a paraphrasing transcript passes
    project2 = make(tmp_path / "p2")
    code, _out, err = fire(project2, stop_payload(project2, "PARAPHRASE_TRANSCRIPT"))
    assert code == 0, err
    # neither source gives text
    code, _out, err = fire(project2, stop_payload(project2, None, transcript_name="absent.jsonl"))
    assert code == 10, err
    assert "read-walls/final_message_unreadable" in err, err
    # an empty transcript
    code, _out, err = fire(project2, stop_payload(project2, "EMPTY_TRANSCRIPT", transcript_name="po.jsonl"))
    assert code == 10, err
    assert "read-walls/final_message_unreadable" in err, err
    # a non-string message falls to the transcript, then the refusal
    code, _out, err = fire(project2, stop_payload(project2, "PARAPHRASE_TRANSCRIPT", last_assistant_message=3))
    assert code == 0, err  # the transcript paraphrases
    code, _out, err = fire(project2, stop_payload(project2, None, last_assistant_message=3, transcript_name="absent.jsonl"))
    assert code == 10, err
    # an unreadable holdout file: the check cannot measure
    project3 = make(tmp_path / "p3")
    scenario = project3 / ".factory" / "holdout" / "HS-001.md"
    scenario.chmod(0o000)
    try:
        code, _out, err = fire(project3, stop_payload(project3, f"{_QUOTE} and so on."))
        assert code == 10, err
        assert "read-walls/final_message_unreadable" in err, err
    finally:
        scenario.chmod(0o644)


def test_stop_multi_turn_transcript(tmp_path):
    """D10's cut, worked (finding WR-walls-read-12): the text after the LAST
    user line — a quote before the last user line is wiped and passes, the
    same quote after it blocks; both orders."""
    project = make(tmp_path)
    transcripts = project / ".factory" / "local" / "transcripts"

    def turn(role, text):
        return {
            "type": role,
            "message": {"role": role, "content": [{"type": "text", "text": text}]},
        }

    quoted = f"{_QUOTE} and so on."
    # order A: quote, user, paraphrase — the quote is before the last user
    transcript = transcripts / "multi-a.jsonl"
    transcript.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        turn("user", "read it"),
        turn("assistant", quoted),
        turn("user", "again"),
        turn("assistant", _PARAPHRASE),
    ]
    transcript.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    payload = stop_payload(project, None, transcript_name="multi-a.jsonl")
    code, _out, err = fire(project, payload)
    assert code == 0, err
    # order B: paraphrase, user, quote — the quote stands after the last user
    transcript = transcripts / "multi-b.jsonl"
    lines = [
        turn("user", "read it"),
        turn("assistant", _PARAPHRASE),
        turn("user", "again"),
        turn("assistant", quoted),
    ]
    transcript.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    payload = stop_payload(project, None, transcript_name="multi-b.jsonl")
    code, _out, err = fire(project, payload)
    assert code == 10, err
    assert "read-walls/quotes_scenario" in err, err


def test_stop_scope(tmp_path):
    """T26: a quoting reply from a workflow step, from a row denying
    `holdout`, with the wall off: no check."""
    project = make(tmp_path)
    # a workflow step's reply
    payload = stop_payload(
        project, None, agent="vsdd-factory:scenario-reviewer",
        transcript_name="subagents/workflows/step.jsonl",
    )
    payload["last_assistant_message"] = f"{_QUOTE} and more"
    code, _out, err = fire(project, payload)
    assert code == 0, err
    # a row that denies holdout: no check
    denier = stop_payload(project, f"{_QUOTE} and so on.", agent="vsdd-factory:product-owner")
    denier["agent_type"] = "vsdd-factory:implementer"
    code, _out, err = fire(project, denier)
    assert code == 0, err
    # the wall off: no check
    relaxed = make(tmp_path / "off")
    (relaxed / ".factory" / "factory.toml").write_text(
        "schema = 1\n[hooks]\nmain_session_wall = false\n", encoding="utf-8"
    )
    code, _out, err = fire(relaxed, stop_payload(relaxed, f"{_QUOTE} and so on."))
    assert code == 0, err
