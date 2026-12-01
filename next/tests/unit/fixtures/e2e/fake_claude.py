#!/usr/bin/env python3
"""The stand-in ``claude`` binary of the driver tests (plan first-run.md
section 7, ``fake_claude.py``; ORDER-6 rule 7).

Run as a binary it answers the command line ``run_attempt`` builds, writes
the platform records and hook payloads a real session leaves behind, prints
the session result as ``--output-format json`` does, and exits with the
scripted code. The scenario comes from ``FAKE_CLAUDE_PLAN`` in the
environment -- a JSON file the test writes:

    {
      "session_id": "s-1",
      "result": {...},            # the session result object
      "exit_code": 0,             # default: 0
      "stderr": "text",           # standard error text
      "plugin_script": true,      # record script/scriptPath = the plugin's story.js
      "script_override": "text",  # ... or this text (an improvised launch)
      "status": "completed",      # the run record's status
      "record_extra": {},         # keys merged into the run record
      "agents": [                 # workflowProgress entries, in order
         {"agentId": "a1", "agentType": "vsdd-factory:clerk",
          "model": "claude-sonnet-5-5", "state": "done", "label": "survey"}
      ],
      "transcripts": {"a1": [...]},  # per agent id, transcript records
      "payloads": [ {...} ],         # raw hook payloads, as the runner captures them
      "event": {...},                # one event-log line, as the hooks write
      "plant_memory": "name.md",     # memory file(s) the session writes into its
                                     #   project slug's memory/ folder (E2RUN-7)
      "num_records": 1               # default 1; 2 makes a session with two records
    }

``write_fake_world`` is the library form the scripted delivery and the tests
call directly; the binary form is a thin shell over it, so both write the
same shape and the checks are exercised against one emitter.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import sys
import time
from pathlib import Path

# -*- landing paths -----------------------------------------------------------


class RefusesRealHome(Exception):
    """Raised when the stand-in would write the fake world into the user's
    real ``~/.claude`` (S6R-first-run-C1-2)."""


def session_folder(home: Path, project: Path, session_id: str) -> Path:
    """The platform's session folder (item 55): ``<home>/projects/<the
    project path, each / and . a ->/<session id>/``."""
    slug = str(project).replace("/", "-").replace(".", "-")
    return Path(home) / "projects" / slug / session_id


def _guard_real_home(home: Path, plan: dict) -> None:
    """Refuse to write the fake world into the user's real ``~/.claude``
    (S6R-first-run-C1-2): a driver test without its own ``--claude-home``
    fails here, instead of scattering fake session folders into the real
    home for :func:`collect` to read."""
    writes = (
        int(plan.get("num_records", 1)) > 0
        or bool(plan.get("payloads"))
        or bool(plan.get("event"))
    )
    if not writes:
        return
    real = Path.home() / ".claude"
    if home.expanduser().resolve(strict=False) == real.resolve(strict=False):
        raise RefusesRealHome(
            "fake_claude refuses to write the fake session world into the real "
            f"{real}: a driver test passes --claude-home <temporary directory>"
        )


def write_fake_world(
    *,
    home: Path,
    project: Path,
    capture: Path,
    plan: dict,
    plugin_dir: Path | None = None,
) -> dict:
    """Materialise one session's platform world and hook payloads. Returns
    where the run record was written."""
    import secrets

    _guard_real_home(home, plan)
    session_id = plan.get("session_id") or f"fake-{secrets.token_hex(4)}"
    folder = session_folder(home, project, session_id)
    record_ids: list[str] = []
    for index in range(int(plan.get("num_records", 1))):
        record_id = plan.get("record_id") or f"wf_{secrets.token_hex(6)}"
        record_ids.append(record_id)
        script, script_path = _script_fields(plan, plugin_dir, folder, record_id)
        record = {
            "runId": record_id,
            "script": script,
            "scriptPath": str(script_path),
            "status": plan.get("status", "completed"),
            "result": plan.get("workflow_result", {"status": "done"}),
            "agentCount": len(plan.get("agents", [])),
            "workflowProgress": list(plan.get("agents", [])),
        }
        if plan.get("killed_record"):
            record.update({"result": None, "error": plan["killed_record"]})
        record.update(dict(plan.get("record_extra", {})))
        record_file = folder / "workflows" / f"{record_id}.json"
        record_file.parent.mkdir(parents=True, exist_ok=True)
        record_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

        transcripts = plan.get("transcripts", {})
        for agent in plan.get("agents", []):
            agent_id = agent.get("agentId", "agent")
            lines = transcripts.get(agent_id, _default_transcript(agent))
            transcript = folder / "subagents" / "workflows" / record_id / f"agent-{agent_id}.jsonl"
            transcript.parent.mkdir(parents=True, exist_ok=True)
            transcript.write_text(
                "".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8"
            )
            meta = transcript.with_suffix(".meta.json")
            meta.write_text(json.dumps({"agentId": agent_id, "label": agent.get("label", "")}), encoding="utf-8")
            journal = transcript.parent / "journal.jsonl"
            journal.write_text(
                json.dumps({"kind": "launched"}) + "\n"
                + json.dumps({"kind": "started", "agentId": agent_id}) + "\n"
                + json.dumps({"kind": "result", "agentId": agent_id}) + "\n",
                encoding="utf-8",
            )

    for payload in plan.get("payloads", []):
        event = payload.get("hook_event_name", "Unknown")
        tool = payload.get("tool_name", "") or "call"
        target = capture / str(event)
        target.mkdir(parents=True, exist_ok=True)
        stamp = f"{int(time.time() * 1000):013d}-{secrets.token_hex(4)}"
        (target / f"{tool or 'call'}-{stamp}.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )
    planted = plan.get("plant_memory")
    if planted:
        # The memory note a main session writes into its project slug's
        # memory folder, as run 1's session did (E2RUN-7): a file the next
        # attempt in the run directory is warned about.
        names = [planted] if isinstance(planted, str) else list(planted)
        memory = folder.parent / "memory"
        memory.mkdir(parents=True, exist_ok=True)
        for name in names:
            (memory / name).write_text("a note the main session wrote\n", encoding="utf-8")
    if record_ids or plan.get("payloads"):
        _write_session_payloads(capture, session_id, project)
    if plan.get("payloads"):
        meta = capture / "_meta.json"
        if not meta.exists():
            meta.write_text(json.dumps({"captured_by": "fake_claude"}, indent=2), encoding="utf-8")
    if plan.get("event"):
        # One event-log line, as the plugin's hooks would have written: the
        # session's id is what hooks_healthy joins the attempts by.
        events = Path(project) / ".factory" / "local" / "events"
        events.mkdir(parents=True, exist_ok=True)
        line = dict(plan["event"])
        line.setdefault("session_id", session_id)
        with open(events / "fake.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps(line) + "\n")
    if record_ids:
        return folder / "workflows" / f"{record_ids[0]}.json"
    return folder


def _write_session_payloads(capture: Path, session_id: str, project: Path) -> None:
    """The session-level payloads a real capture holds beside the tool
    payloads, with exactly the real keys (E2RUN-8; shapes copied from
    run 2's capture, values replaced). Neither carries permission_mode."""
    import secrets

    slug = str(project).replace("/", "-").replace(".", "-")
    transcript = f"{{home}}/.claude/projects/{slug}/{session_id}.jsonl"
    shapes = (
        ("SessionStart", {"source": "startup"}),
        ("SessionEnd", {"prompt_id": f"{session_id}-prompt", "reason": "other"}),
    )
    for event, extra in shapes:
        payload = {
            "session_id": session_id,
            "transcript_path": transcript,
            "cwd": "{root}",
            "hook_event_name": event,
            **extra,
        }
        target = capture / event
        target.mkdir(parents=True, exist_ok=True)
        stamp = f"{int(time.time() * 1000):013d}-{secrets.token_hex(4)}"
        (target / f"call-{stamp}.json").write_text(json.dumps(payload), encoding="utf-8")


def _script_fields(plan: dict, plugin_dir: Path | None, folder: Path, record_id: str):
    """The record's ``script`` and ``scriptPath``: the plugin's story.js byte
    for byte by default, or an improvised text."""
    if plan.get("script_override") is not None:
        text = str(plan["script_override"])
        path = folder / "workflows" / "scripts" / f"improvised-{record_id}.js"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return text, path
    source = Path(plugin_dir or ".") / "workflows" / "story.js"
    text = source.read_text(encoding="utf-8") if source.is_file() else ""
    path = folder / "workflows" / "scripts" / f"story-{record_id}.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text, path


def _default_transcript(agent: dict) -> list[dict]:
    """One assistant record with one admitted tool call: the least a real
    step transcript holds (item 55)."""
    return [
        {
            "type": "assistant",
            "message": {
                "content": [
                    {
                        "type": "tool_use",
                        "id": f"tool-{agent.get('agentId', 'a')}",
                        "name": "Bash",
                        "input": {"command": "echo ok"},
                    }
                ]
            },
        },
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"tool-{agent.get('agentId', 'a')}", "is_error": False}]}},
    ]


# -*- the binary ---------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    argv = _argv(argv)
    if "--version" in argv:
        version = "2.1.332"
        if os.environ.get("FAKE_CLAUDE_PLAN") and Path(os.environ["FAKE_CLAUDE_PLAN"]).is_file():
            plan = json.loads(Path(os.environ["FAKE_CLAUDE_PLAN"]).read_text(encoding="utf-8"))
            version = str(plan.get("version", version))
        print(f"fake-claude {version} (a stand-in, not Claude Code)")
        return 0
    plan_path = os.environ.get("FAKE_CLAUDE_PLAN", "")
    if not plan_path or not Path(plan_path).is_file():
        print(json.dumps({"subtype": "error_no_plan", "is_error": True, "num_turns": 0}))
        return 1
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    # A per-attempt plan laid over the base (RE 4.4): the capture directory
    # names the attempt, so `attempts: {"<n>": {...}}` overlays the plan's
    # keys for that one attempt -- attempt 1 sleeps, attempt 2 answers.
    plan = dict(plan)
    capture_match = re.search(
        r"attempt-(\d+)", os.environ.get("VSDD_FACTORY_HOOKS_CAPTURE", "")
    )
    if capture_match:
        plan.update(dict(plan.get("attempts") or {}).get(capture_match.group(1), {}))
    if plan.get("dump_env"):
        Path(plan["dump_env"]).write_text(
            json.dumps(dict(os.environ), indent=2), encoding="utf-8"
        )
    # A marker a test can wait for: the fake's own word that it reached its
    # sleep. It says nothing about where the driver's main thread stands; a
    # test that must interrupt the driver's wait loop proves that separately,
    # as test_sigint_kills_and_records does with WatchedPopen (seam-2-C1-4,
    # seam-3-C2-1).
    if plan.get("ready_file"):
        Path(plan["ready_file"]).write_text("ready\n", encoding="utf-8")
    # Its own signal mask at start (WR-e2e-story-C2-1): the ruled test
    # reads the child's mask instead of racing a delivered signal -- the
    # file holds the blocked signals' names, empty of SIGINT and SIGTERM
    # when the child never starts with a blocked signal.
    if plan.get("child_mask"):
        blocked = signal.pthread_sigmask(signal.SIG_BLOCK, [])
        names = sorted(the_signal.name for the_signal in blocked)
        Path(plan["child_mask"]).write_text(json.dumps(names), encoding="utf-8")
    if plan.get("sleep"):
        time.sleep(float(plan["sleep"]))
    known = _parse(argv)  # the flags of 3.5 are parsed and only recorded
    project = Path.cwd()
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR", str(Path.home() / ".claude")))
    capture = os.environ.get("VSDD_FACTORY_HOOKS_CAPTURE", "")
    try:
        write_fake_world(
            home=home,
            project=project,
            capture=Path(capture) if capture else home / "capture-unused",
            plan=plan,
            plugin_dir=Path(known.plugin_dir) if known.plugin_dir else None,
        )
    except RefusesRealHome as exc:
        print(str(exc), file=sys.stderr)
        return 3  # nothing was written into the real home (S6R-first-run-C1-2)
    plan_result = plan.get("result")
    if plan_result is not None:
        print(json.dumps(plan_result))
    stderr = plan.get("stderr", "")
    if stderr:
        print(stderr, file=sys.stderr)
    return int(plan.get("exit_code", 0))


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="fake_claude")
    parser.add_argument("-p", "--prompt", dest="prompt", default="")
    parser.add_argument("--plugin-dir", dest="plugin_dir", default="")
    parser.add_argument("--output-format", dest="output_format", default="json")
    parser.add_argument("--model", default="")
    parser.add_argument("--effort", default="")
    parser.add_argument("--max-budget-usd", dest="max_budget_usd", default="")
    parser.add_argument("--permission-mode", dest="permission_mode", default="")
    parser.add_argument("--settings", default="")
    parser.add_argument("--setting-sources", dest="setting_sources", default="")
    parser.add_argument("--allowedTools", default="")
    parser.add_argument("--strict-mcp-config", action="store_true")
    parser.add_argument("--append-system-prompt", default="")
    known, _rest = parser.parse_known_args(_argv(argv))
    return known


def _argv(argv: list[str] | None) -> list[str]:
    import shlex

    argv = list(argv if argv is not None else sys.argv[1:])
    return shlex.split(argv[0]) if len(argv) == 1 and " " in argv[0] else argv


if __name__ == "__main__":
    sys.exit(main())
