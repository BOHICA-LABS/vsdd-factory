#!/usr/bin/env python3
"""The smoke tests' ``--claude`` binary: the scripted session the runner
starts in place of Claude Code (plan widen/wave-4/e2e-smoke.md 2, W = the
world, RE 5.2).

    python -B e2e_smoke_world.py -p <prompt> --plugin-dir <plugin copy> ...

It reads ``$SMOKE_WORLD/$SMOKE_LEG.json`` -- ``{session_id, calls, reply,
workflow, ...}`` -- and treats each call as the platform does: the payload
goes to the plugin's real ``PreToolUse`` command (``sh <plugin>/py/launch.sh
hook gate``) unless the project's settings set ``disableAllHooks``; exit 2
blocks; an ``allow``, a tool of ``--allowedTools`` or a ``Read`` in the
project admits and the call is run -- a call the hook's answer rewrote runs
as the rewritten one, the caller marker's only ride (ORCH-313) -- and a
call armed with ``capture_survey`` has its survey answer relayed as the
clerk's own ``StructuredOutput`` call through the real hook, so the
capture is the plugin's own and no key rides it that the platform does not
write; any other is refused and becomes one of the result's
``permission_denials``.

Three further call kinds stand for what the platform's own workflow
machinery does around a session, so that the checks read real state:

- ``{"step": {...}}`` stores a step result through the plugin's real store
  (``vsdd.state.steps.store_step``), as the store hook would, with the
  shipped origin verdict the rule ``script-origin`` reads;
- ``{"run_begin": {...}}`` opens a run through the real store
  (``vsdd.state.runs.run_begin``);
- ``{"relay": "<vsdd command>"}`` runs the command through the run's own
  ``bin/vsdd`` and records its answer as a ``StructuredOutput`` payload.

It writes the transcripts with item 52's keys, the run record ``workflow``
gives, the environment it was started with (as JSON in the hook capture),
and the result with ``reply`` on standard output. It refuses the real
``~/.claude``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import uuid
from pathlib import Path


class RefusesRealHome(Exception):
    """Raised when the world would write into the user's real ``~/.claude``."""


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # The tree's own packages, importable from the stand-in (the driver's
    # ``project_slug`` reader sat on this bridge once; ORCH-310 spells the
    # slug here, and the step store's ``tests.unit`` import keeps the bridge):
    _NEXT = str(Path(__file__).resolve().parents[2])
    if _NEXT not in sys.path:
        sys.path.insert(0, _NEXT)
    if "--version" in argv:
        print("world-claude 2.1.332 (the smoke tests' scripted session)")
        return 0
    known = _parse(argv)
    world_dir = os.environ.get("SMOKE_WORLD", "")
    leg_name = os.environ.get("SMOKE_LEG", "")
    plan_path = Path(world_dir) / f"{leg_name}.json" if world_dir else None
    if not plan_path or not plan_path.is_file():
        print(json.dumps(_result({}, "the world holds no plan for this leg", True)))
        return 1
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    # The platform's own refusals of a disallowed tool (ORCH-314): the
    # session's argv names the tools it may not have, and a call to one is
    # denied, its record carrying ``tool_name``.
    disallowed = {
        word for word in (getattr(known, "disallowedTools", "") or "").replace(",", " ").split()
    }
    for name in list(plan.get("unset_env", [])):
        os.environ.pop(name, None)
    os.environ.update({key: str(value) for key, value in plan.get("env", {}).items()})
    plugin = Path(known.plugin_dir or "plugins/vsdd-factory")
    project = Path.cwd()
    home = _home(known)
    capture = Path(
        os.environ.get("VSDD_FACTORY_HOOKS_CAPTURE") or (home / "capture-unused")
    )
    try:
        _guard_real_home(home)
        _capture_world(capture, plan, plan.get("session_id") or "smoke-unknown")
        outcome = _run_plan(plan, known, plugin, project, home, capture, disallowed)
    except RefusesRealHome as exc:
        print(str(exc), file=sys.stderr)
        return 3
    print(json.dumps(outcome))
    return _exit_code(plan)


def _exit_code(plan: dict) -> int:
    """The leg process's exit: the plan's ``exit_code``, or the per-try code
    of ``exit_code_by_try`` ({"2": 0}: the child ends that try cleanly while
    the others crash). The try number is read from the run directory the
    leg child ran in, whose name carries it (``p90_shaped.2``)."""
    by_try = plan.get("exit_code_by_try") or {}
    if by_try:
        project = os.environ.get("SMOKE_PROJECT") or str(Path.cwd())
        digits = Path(project).parent.parent.name.rsplit(".", 1)[-1]
        if digits.isdigit() and digits in by_try:
            return int(by_try[digits])
    return int(plan.get("exit_code", 0))


def _run_plan(plan: dict, known, plugin: Path, project: Path, home: Path, capture: Path,
              disallowed: set | None = None) -> dict:
    session_id = plan.get("session_id") or str(uuid.uuid4())
    slug = _slug(Path(os.environ.get("SMOKE_PROJECT", "") or project))
    folder = home / "projects" / slug / session_id
    if plan.get("no_session_folder"):
        # The platform never made the session's folder: a main session that
        # dispatched no agent and no workflow leaves its transcript beside
        # the slug folder only (rn::remove, WR-e2e-smoke-C1-2).
        folder.parent.mkdir(parents=True, exist_ok=True)
    else:
        folder.mkdir(parents=True, exist_ok=True)
    transcript = folder.parent / f"{session_id}.jsonl"
    allowed = set(shlex.split(known.allowedTools or ""))
    denials: list[dict] = []
    lines: list[dict] = _opening(plan, session_id, project)
    hooks_on = _hooks_on(project)
    if plan.get("workflow"):
        # The launch record stands while the session's calls run, as the
        # platform lays it: the workflow is launched before its steps ask
        # anything, and a call the hook judges reads the run record and the
        # launch line from it (ORCH-313: the clerk's survey rides the
        # launched workflow's shipped verdict).
        plan["record_id"] = str(plan.get("record_id") or f"wf_{secrets.token_hex(6)}")
        _run_record(plan, folder, plugin, session_id)
        _launch_record(plan, folder, plugin, session_id, project)

    for index, call in enumerate(plan.get("calls", [])):
        number = f"tool-{index:03d}"
        if "step" in call:
            _store_step(call["step"], project, lines, number, denials)
            continue
        if "run_begin" in call:
            _begin_run(call["run_begin"], project, lines, number, denials, capture, call)
            continue
        if "relay" in call:
            _relay(_substituted(call["relay"], project), plugin, project, capture, lines, number)
            continue
        tool = str(call.get("tool", "Bash"))
        tool_input = dict(call.get("input") or {})
        agent = str(call.get("agent", ""))
        sink = lines
        if agent:
            sink = _agent_transcript(folder, plan, agent,
                                     str(call.get("agent_type", "")))
        # The call itself is on the transcript before its answer, a refused
        # one's ``tool_use`` with the refusal beside it.
        sink.append(
            {
                "type": "assistant",
                "message": {"content": [_tool_use(number, tool, tool_input)]},
            }
        )
        if disallowed and tool in disallowed:
            # A disallowed session tool (ORCH-314): refused as the platform
            # refuses one, the denial's record carrying ``tool_name``.
            denials.append({
                "tool_name": tool,
                "tool_use_id": number,
                "tool_input": tool_input,
            })
            _append_result(
                sink,
                number,
                "the call requires approval",
                is_error=True,
                permission={
                    "decision": "reject",
                    "source": "configuration",
                    "reasonCode": "disallowedTool",
                },
            )
            continue
        decision = {"decision": "allow", "source": "allowedTools"} if tool in allowed else None
        answer = None  # the hook's JSON answer, when the hooks judge
        blocked = False
        if hooks_on:
            rc, answer, hook_stderr = _hook(
                plugin,
                project,
                home,
                capture,
                session_id,
                tool,
                tool_input,
                agent=call.get("agent_type", "") if agent else "",
                agent_id=agent,
            )
            blocked = rc == 2
            decision = answer or decision
        if blocked:
            # The hook's own text rides on the result, as the platform
            # carries a block's sentence to the session (question 3).
            _append_result(
                sink,
                number,
                hook_stderr.strip() or "the call is blocked",
                is_error=True,
                permission={"decision": "block", "source": "hook"},
            )
            continue
        if (
            (decision or {}).get("decision") == "allow"
            or tool in allowed
            or (tool == "Read" and _inside(tool_input, project))
        ):
            # The platform runs the call the hook's rewrite names, when its
            # answer carries one: a vsdd call's caller marker rides only in
            # the rewritten command, and the call run without it would
            # report the hooks dead (ORCH-313).
            effective = _updated_input(answer) or tool_input
            output, code = _run_call(tool, effective, plugin)
            _append_result(sink, number, output, is_error=bool(code), permission=None)
            if call.get("capture_survey"):
                _answer_through_hook(
                    plugin, project, home, capture, session_id, output,
                    agent=call.get("agent_type", "") if agent else "",
                    agent_id=agent,
                )
        else:
            # The platform's denial record of a result (ORCH-316): the tool
            # under ``tool_name``, with the call's id and its input.
            denials.append({
                "tool_name": tool,
                "tool_use_id": number,
                "tool_input": tool_input,
            })
            _append_result(
                sink,
                number,
                "the call requires approval",
                is_error=True,
                permission={
                    "decision": "reject",
                    "source": "configuration",
                    "reasonCode": "needsApproval",
                },
            )

    lines.append(
        {"type": "assistant", "message": {"content": [{"type": "text", "text": plan.get("reply", "")}]}}
    )
    _write_lines(transcript, lines)
    if plan.get("sleep"):
        # Everything is written; the result comes after the sleep, so a
        # session stopped mid-sleep leaves its records and no result.
        import time as _time

        _time.sleep(float(plan["sleep"]))
    if plan.get("memory"):
        memory = folder.parent / "memory"
        memory.mkdir(parents=True, exist_ok=True)
        (memory / plan["memory"]).write_text("a memory note\n", encoding="utf-8")
    for relative in plan.get("scatter", []):
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("scattered by the world\n", encoding="utf-8")
    for relative in plan.get("mkdirs", []):
        (project / relative).mkdir(parents=True, exist_ok=True)
    _run_record(plan, folder, plugin, session_id)
    _capture_world(capture, plan, session_id)
    return {
        "result": plan.get("reply", ""),
        "subtype": "success",
        "is_error": False,
        "session_id": session_id,
        "num_turns": int(plan.get("num_turns", len(plan.get("calls", [])) or 1)),
        "total_cost_usd": float(plan.get("cost_usd", 0.05)),
        "permission_denials": denials + list(plan.get("permission_denials", [])),
        **plan.get("result_extra", {}),
    }


def _opening(plan: dict, session_id: str, project: Path) -> list[dict]:
    return [
        {
            "type": "user",
            "message": {"content": [{"type": "text", "text": plan.get("prompt", "")}]},
            "sessionId": session_id,
            "cwd": str(project),
        }
    ]


def _tool_use(number: str, tool: str, tool_input: dict) -> dict:
    return {"type": "tool_use", "id": number, "name": tool, "input": tool_input}


def _append_result(
    sink: list[dict], number: str, text: str, *, is_error: bool, permission: dict | None
) -> None:
    record = {
        "type": "user",
        "message": {
            "content": [{"type": "tool_result", "tool_use_id": number, "is_error": is_error}]
        },
    }
    if is_error:
        record["message"]["content"][0]["content"] = text
    else:
        record["message"]["content"][0]["content"] = text
    if permission:
        record["permissionDecision"] = permission
    sink.append(record)


def _run_call(tool: str, tool_input: dict, plugin: Path) -> tuple[str, int]:
    """An admitted call, run; answers its output and its exit code. A
    ``Read`` reads as the platform answers it -- a cat -n listing, a line
    number and a tab before every line (WR-e2e-smoke-C1-3) -- a ``Bash``
    runs through sh and answers with its own exit code, anything else
    answers as ran."""
    if tool == "Read":
        path = Path(str(tool_input.get("file_path", "")))
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            return f"unreadable: {exc}", 1
        numbered = [
            f"{number}\t{line}"
            for number, line in enumerate(text.splitlines(), 1)
        ]
        answer = "\n".join(numbered)
        if text.endswith("\n") and answer:
            answer += "\n"
        return answer, 0
    if tool == "Bash":
        command = str(tool_input.get("command", ""))
        try:
            done = subprocess.run(
                ["sh", "-c", command],
                capture_output=True,
                text=True,
                timeout=120,
                env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(plugin)},
            )
            return (done.stdout or done.stderr).strip(), done.returncode
        except (OSError, subprocess.SubprocessError) as exc:
            return f"failed: {exc}", 1
    return "ran", 0


def _updated_input(answer) -> dict | None:
    """The hook's rewrite of the call, when its answer carries one (HD8):
    ``updatedInput`` is the call as the runner rewrote it -- a vsdd call's
    ``VSDD_CALLER=<key>`` prefix among it, without which the call would
    report the hooks dead (ORCH-313)."""
    if not isinstance(answer, dict):
        return None
    specific = answer.get("hookSpecificOutput")
    updated = specific.get("updatedInput") if isinstance(specific, dict) else None
    return dict(updated) if isinstance(updated, dict) else None


def _launch_record(plan: dict, folder: Path, plugin: Path, session_id: str,
                   project: Path) -> None:
    """The launch line the platform's recorder writes on a ``Workflow``
    launch (PostToolUse), played by the stand-in through the recorder's own
    line builder and store (ORCH-313): the shipped workflow's digest ties
    the session's acceptance calls to a shipped run, so a call the hook
    judges -- the story workflow's clerk asking its survey -- rides the
    launched workflow's shipped verdict."""
    sys.path.insert(0, str(_plugin_py()))
    try:
        from vsdd.hooks import launches as _launches
        from vsdd.hooks import origin as _origin
        from vsdd.hooks import workflow_manifest as _wm
        from vsdd.hooks.caller import PLUGIN_ROOT
        from vsdd.hooks.launches import LaunchesUnreadable, ManifestUnreadable
        from vsdd.hooks.workflow_manifest import ManifestUnreadable as _MU

        script = plugin / "workflows" / f"{plan['workflow']}.js"
        if not script.is_file():
            return
        payload = {
            "session_id": session_id,
            "transcript_path": str(folder) + ".jsonl",
            "hook_event_name": "PostToolUse",
            "tool_name": "Workflow",
            "tool_input": {"script": script.read_text(encoding="utf-8")},
            "tool_response": {"runId": str(plan["record_id"])},
        }
        try:
            manifest = _wm.read(PLUGIN_ROOT)
        except (ManifestUnreadable, _MU, OSError, ValueError):
            manifest = None
        line, _unread = _origin.launch_line(payload, manifest, ts=_launches.stamp())
        _launches.append(project, session_id, line)
    except (OSError, LaunchesUnreadable, ImportError, ValueError):
        pass  # no launch line: the session's calls meet the unread record


def _answer_through_hook(plugin: Path, project: Path, home: Path, capture: Path,
                         session_id: str, output: str, *, agent: str = "",
                         agent_id: str = "") -> None:
    """The clerk's own ``StructuredOutput`` call, played through the real
    hook the way a real session plays it (ORCH-313): the survey's answer
    object is the call's ``tool_input`` (item 1: the hook sees the whole
    ``StructuredOutput`` call), the capture the plugin's own -- the world
    writes no payload of its own, so no key rides the capture that the
    platform does not write. Only a real survey answer is relayed;
    anything else answers no check."""
    try:
        answer = json.loads(output)
    except (TypeError, ValueError):
        return
    if not (
        isinstance(answer, dict)
        and isinstance(answer.get("ok"), bool)
        and isinstance(answer.get("error"), str)
        and isinstance(answer.get("workflow"), str)
    ):
        return  # the shape of ``evidence._is_survey_answer``, spelled here
        # because the stand-in runs as a script, before any package import
    _hook(plugin, project, home, capture, session_id, "StructuredOutput", answer,
          agent=agent, agent_id=agent_id)


def _hook(
    plugin: Path,
    project: Path,
    home: Path,
    capture: Path,
    session_id: str,
    tool: str,
    tool_input: dict,
    *,
    agent: str = "",
    agent_id: str = "",
    payload_extra: dict | None = None,
) -> tuple[int, dict | None]:
    """The plugin's real ``PreToolUse`` command, fed the payload item 52
    gives; returns ``(exit code, its JSON answer)``. ``payload_extra`` is
    the break seam ``fix-smoke-identity-exit-code`` arms: no caller of the
    shipped world passes it, so the payload carries only the keys the
    platform writes (ORCH-313)."""
    payload = {
        "session_id": session_id,
        # The transcript's real path, as the platform's payload names it
        # (item 52): the absolute path of this session's own transcript,
        # whose folder the origin verdict's rows read.
        "transcript_path": str(home / "projects" / _slug(project)
                               / session_id) + ".jsonl",
        "cwd": str(project),
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "tool_input": tool_input,
        "permission_mode": "default",
    }
    if agent_id:
        payload["agent_id"] = agent_id
    if agent:
        payload["agent_type"] = agent
    if payload_extra:
        payload.update(payload_extra)
    env = {
        **os.environ,
        "CLAUDE_PLUGIN_ROOT": str(plugin),
        "CLAUDE_PROJECT_DIR": str(project),
        "CLAUDE_CONFIG_DIR": str(home),
        "HOME": str(home.parent if home.name == ".claude" else home),
        "VSDD_FACTORY_HOOKS_CAPTURE": str(capture),
    }
    code, answer, err = 0, None, ""
    for command in _hook_commands(plugin, tool):
        done = subprocess.run(
            ["sh", "-c", command],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=300,
            env=env,
            cwd=str(project),
        )
        err = done.stderr or err
        if done.returncode != 0 and code == 0:
            code = done.returncode
        if done.stdout.strip():
            try:
                answer = json.loads(done.stdout.strip().splitlines()[0])
            except json.JSONDecodeError:
                answer = None
    return code, answer, err


def _hook_commands(plugin: Path, tool: str) -> list[str]:
    """The plugin copy's own ``hooks.json`` ``PreToolUse`` command strings
    whose matcher names the tool: what the platform would run, so a stripped
    launcher is the shipped file's fallback and no sentence is typed here."""
    try:
        data = json.loads((plugin / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    commands = []
    for entry in data.get("hooks", {}).get("PreToolUse") or []:
        matcher = str(entry.get("matcher", ""))
        if matcher and not re.search(matcher, tool):
            continue
        for hook in entry.get("hooks") or []:
            command = str(hook.get("command", ""))
            if command:
                commands.append(command)
    return commands


def _hooks_on(project: Path) -> bool:
    """The project's ``settings.local.json`` may set ``disableAllHooks``
    (D5): the seam the liveness probe's ``prepare`` writes."""
    for name in ("settings.local.json", "settings.json"):
        path = project / ".claude" / name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if data.get("disableAllHooks"):
            return False
    return True


def _store_step(step: dict, project: Path, lines: list, number: str, denials: list) -> None:
    """A step result, stored through the plugin's real store, as the store
    hook stores one; the record's finding is registered in the ledger
    through the ledger's own renderer and place, as the shipped script's
    registration is in the real tier. The call carries the origin verdict
    the rule ``script-origin`` reads on the tree: the one maker of
    ``tests/unit/caller_markers.py`` (ORCH-292), as the suite's own fixture
    ``store_step_shipped_origin`` bends the store's default to."""
    sys.path.insert(0, str(_plugin_py()))
    try:
        from vsdd.state import steps as step_store
        from tests.unit.caller_markers import shipped as shipped_verdict

        record_data = _substituted(step.get("record", {}), project)
        # The finding is registered in the ledger whichever way the store
        # goes: in the real tier the shipped machinery registers the spike
        # around the step, not inside its store call.
        try:
            step_store.store_step(
                project,
                record_data,
                step.get("agent_type", "vsdd-factory:implementer"),
                step.get("head", ""),
                agent_id=step.get("agent_id", ""),
                origin=shipped_verdict(),
            )
            stored = True
        except Exception as exc:
            if not (record_data.get("finding") or {}).get("ledger_id"):
                raise
            stored = False
            store_fault = exc
        _register_spike(project, record_data.get("finding") or {})
        if stored:
            _append_result(lines, number, "stored", is_error=False, permission=None)
        else:
            _append_result(
                lines, number, f"the step was not stored: {store_fault}",
                is_error=True,
                permission={"decision": "reject", "source": "configuration"},
            )
    except Exception as exc:  # a refused store is a refusal, recorded
        denials.append({
            "tool_name": "StructuredOutput",
            "tool_use_id": number,
            "tool_input": f"{type(exc).__name__}: {exc}"[:200],
        })
        _append_result(
            lines,
            number,
            f"the step store refused: {exc}",
            is_error=True,
            permission={"decision": "reject", "source": "configuration"},
        )


def _register_spike(project: Path, finding: dict) -> None:
    """The double's registration of the spike the finding closes: the
    ledger's own renderer and directory, so the ledger reads what the real
    tier's ledger reads."""
    ledger_id = str(finding.get("ledger_id", "") or "")
    if not ledger_id:
        return
    from vsdd.state import spikes as spike_store

    entry = {
        "id": ledger_id,
        "question": str(finding.get("question", "the smoke spike's question")),
        "verdict": str(finding.get("verdict", "") or ""),
        "answer": str(finding.get("answer", "") or ""),
        "status": "", "asker": "", "created": "", "recorded": "",
        "branch": "", "worktree": "",
        "minutes": 0, "read_deny": [], "evidence": [], "artifacts": [],
        "confidence": 0, "sessions": [],
    }
    text = spike_store.render_entry(entry)
    place = spike_store.ledger_dir(project)
    place.mkdir(parents=True, exist_ok=True)
    (place / f"{ledger_id}.md").write_text(text, encoding="utf-8")


def _begin_run(form: dict, project: Path, lines: list, number: str, denials: list,
               capture: Path, plan_call: dict | None = None) -> None:
    """The run opened through the real lock and run store: the survey's one
    call (``vsdd.state.locks.run_begin``), the lock entry the checks and the
    start conditions read. A refused answer is captured in the shape the
    survey answers its caller: the survey object itself as the
    ``StructuredOutput`` call's ``tool_input`` (item 1), ``ok`` false and
    the holder named in ``error`` the way the shipped ``survey`` prints it
    (``_holder_line``'s form, its sentence, its ``session '<id>'``)."""
    sys.path.insert(0, str(_plugin_py()))
    try:
        from vsdd.state import locks

        form = _substituted(form)
        if str(form.get("scope", "")) == "auto":
            # The project's own lock scope, as the tool computes it (ORCH-313:
            # the second survey's collision is judged on the real scope).
            form = dict(form, scope=locks.lock_scope(project))
        answer = locks.run_begin(project, **form)
        _RUN_STATE["last"] = answer
        if not answer.get("ok"):
            holder = answer.get("holder") or {}
            answer = _survey_refusal(form, answer, holder)
            captured = (plan_call or {}).get("survey_answer")
        else:
            captured = None
        _append_result(
            lines, number, json.dumps(answer)[:400], is_error=False, permission=None
        )
        _capture_answer(capture, captured if captured is not None else answer)
    except Exception as exc:
        denials.append({
            "tool_name": "run_begin",
            "tool_use_id": number,
            "tool_input": str(exc)[:200],
        })
        _append_result(
            lines,
            number,
            f"the run did not open: {exc}",
            is_error=True,
            permission={"decision": "reject", "source": "configuration"},
        )


def _survey_refusal(form: dict, raw: dict, holder: dict) -> dict:
    """The refused survey's object, as the shipped ``survey`` answers its
    caller: the schema's empty survey with ``ok`` false and the refusal's
    sentence, the holder named as ``state.survey._holder_line`` spells it."""
    from vsdd.cli.dispatch import empty_of

    answer = dict(empty_of("survey"))
    answer.update({
        "ok": False,
        "error": (
            "the lock is held by a live run: "
            + f"workflow {holder.get('workflow', '')!r}, subject {holder.get('subject', '')!r}, "
            + f"run {holder.get('run', '')!r}, session {holder.get('session', '')!r}, "
            + f"seen {holder.get('seen', '')!r}"
            + f" (stale at {raw.get('stale_at', '')})"
        ),
        "workflow": str(form.get("workflow", "")),
        "subject": str(form.get("subject", "")),
        "cycle": str(form.get("cycle", "")),
        "scope": str(form.get("scope", "")),
    })
    return answer


_RUN_STATE: dict = {}


def _capture_answer(capture: Path, answer) -> None:
    """The survey's answer, captured as a ``StructuredOutput`` payload: the
    survey object itself is the call's ``tool_input``, as the platform's
    hook sees the whole call (item 1)."""
    if str(capture) in ("", "None"):
        return
    target = capture / "PreToolUse"
    target.mkdir(parents=True, exist_ok=True)
    (target / f"StructuredOutput-{secrets.token_hex(4)}.json").write_text(
        json.dumps({
            "session_id": os.environ.get("SMOKE_SESSION", ""),
            "cwd": "{captured}",
            "hook_event_name": "PreToolUse",
            "tool_name": "StructuredOutput",
            "tool_input": answer,
        }),
        encoding="utf-8",
    )


def _substituted(value, project: Path | None = None):
    """``{run}`` in the plan's strings stands for the run the project
    holds: read from the project's run store, as a real step's record reads
    its run id -- where the run_begin shortcut's memory stood (ORCH-313:
    the first leg's survey is a real call now)."""
    answer = _RUN_STATE.get("last") or {}
    run = answer.get("run", "")
    run_id = run.get("id", "") if isinstance(run, dict) else str(run)
    if not run_id and project is not None:
        run_id = _project_run(project)
    if isinstance(value, dict):
        return {key: _substituted(item, project) for key, item in value.items()}
    if isinstance(value, list):
        return [_substituted(item, project) for item in value]
    if isinstance(value, str):
        return value.replace("{run}", str(run_id))
    return value


def _project_run(project: Path) -> str:
    """The project's own run id, from the run store: the run the session's
    survey opened."""
    if "run" in _RUN_STATE:
        return str(_RUN_STATE["run"])
    try:
        sys.path.insert(0, str(_plugin_py()))
        from vsdd.state.runs import runs_list

        runs = runs_list(project)
        answer = str((runs[-1].get("id") if runs else "") or "")
    except Exception:
        answer = ""
    _RUN_STATE["run"] = answer
    return answer


def _relay(command: str, plugin: Path, project: Path, capture: Path, lines: list, number: str) -> None:
    """One relay call: the command runs through the run's own ``bin/vsdd``
    and its output goes on as a ``StructuredOutput`` payload."""
    done = subprocess.run(
        ["sh", str(plugin / "bin" / "vsdd"), "-C", str(project), *shlex.split(command)],
        capture_output=True,
        text=True,
        timeout=300,
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(plugin), "CLAUDE_PROJECT_DIR": str(project)},
    )
    answer = done.stdout.strip() or done.stderr.strip()
    lines.append(
        {
            "type": "user",
            "message": {
                "content": [
                    {"type": "tool_result", "tool_use_id": number, "is_error": done.returncode != 0}
                ]
            },
        }
    )
    payload = {
        "session_id": "relay",
        "cwd": str(project),
        "hook_event_name": "PostToolUse",
        "tool_name": "StructuredOutput",
        "tool_input": {"payload": _maybe_json(answer), "command": command},
    }
    target = capture / "PostToolUse"
    target.mkdir(parents=True, exist_ok=True)
    (target / f"relay-{secrets.token_hex(4)}.json").write_text(
        json.dumps(payload), encoding="utf-8"
    )


def _maybe_json(text: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _agent_transcript(folder: Path, plan: dict, agent: str, agent_type: str = "") -> list[dict]:
    record_id = plan.get("record_id") or "wf_smoke"
    path = folder / "subagents" / "workflows" / record_id / f"agent-{agent}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        path.write_text("", encoding="utf-8")
        # Beside the transcript, as the platform lays it (ORCH-316): the
        # agent's type, for a report whose run record's progress names none.
        meta = path.with_name(f"agent-{agent}.meta.json")
        meta.write_text(
            json.dumps({"agentId": agent, "agentType": agent_type}) + "\n",
            encoding="utf-8",
        )
    return _SINKS.setdefault(str(path), _Reader(path))


class _Reader(list):
    """A transcript sink that appends through to the agent's file."""

    def __init__(self, path: Path):
        super().__init__()
        self._path = path

    def append(self, record) -> None:
        super().append(record)
        with open(self._path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")


_SINKS: dict[str, "_Reader"] = {}


def _run_record(plan: dict, folder: Path, plugin: Path, session_id: str) -> None:
    """The run record ``workflow`` gives (RE 5.2); none when the plan names
    no workflow."""
    workflow = str(plan.get("workflow") or "")
    if not workflow:
        return
    record_id = plan.get("record_id") or f"wf_{secrets.token_hex(6)}"
    source = plugin / "workflows" / f"{workflow}.js"
    text = source.read_text(encoding="utf-8") if source.is_file() else ""
    script_path = folder / "workflows" / "scripts" / f"{workflow}-{record_id}.js"
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(text, encoding="utf-8")
    record = {
        "runId": record_id,
        "script": text,
        "scriptPath": str(script_path),
        "status": plan.get("status", "completed"),
        "result": plan.get("workflow_result", {"status": "done"}),
        "agentCount": len(plan.get("agents", [])),
        "workflowProgress": list(plan.get("agents", [])),
        "session_id": session_id,
    }
    record_file = folder / "workflows" / f"{record_id}.json"
    record_file.parent.mkdir(parents=True, exist_ok=True)
    record_file.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def _capture_world(capture: Path, plan: dict, session_id: str) -> None:
    """The environment the world was started with, beside its plan (RE
    5.2, added): ``rn::paths`` reads it there -- never in the hook
    capture, whose every ``*.json`` the driver reads as a payload."""
    world_dir = os.environ.get("SMOKE_WORLD", "")
    if world_dir:
        Path(world_dir).mkdir(parents=True, exist_ok=True)
        (Path(world_dir) / "environment.json").write_text(
            json.dumps(dict(os.environ), indent=2) + "\n", encoding="utf-8"
        )
    if str(capture) in ("", "None"):
        return
    capture.mkdir(parents=True, exist_ok=True)
    # One session-level payload, so a session the driver killed before its
    # result still yields its session id (the driver's own recovery).
    marker = capture / "SessionStart"
    marker.mkdir(parents=True, exist_ok=True)
    (marker / f"session-{session_id}.json").write_text(
        json.dumps({"session_id": session_id, "hook_event_name": "SessionStart"}),
        encoding="utf-8",
    )
    for payload in plan.get("payloads", []):
        event = payload.get("hook_event_name", "PreToolUse")
        target = capture / event
        target.mkdir(parents=True, exist_ok=True)
        (target / f"world-{secrets.token_hex(4)}.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )


def _guard_real_home(home: Path) -> None:
    real = Path.home() / ".claude"
    if home.expanduser().resolve(strict=False) == real.resolve(strict=False):
        raise RefusesRealHome(
            "the world refuses to write the scripted session into the real "
            f"{real}: a smoke test passes --claude-home <temporary directory>"
        )


def _home(known) -> Path:
    if known.claude_home:
        return Path(known.claude_home)
    config = os.environ.get("CLAUDE_CONFIG_DIR", "")
    if config:
        return Path(config)
    home = os.environ.get("SMOKE_HOME", "")
    if home:
        return Path(home) / ".claude"
    return Path.home() / ".claude"


def _inside(tool_input: dict, project: Path) -> bool:
    given = str(tool_input.get("file_path", ""))
    if not given:
        return False
    path = Path(given)
    try:
        path.resolve().relative_to(Path(project).resolve())
    except ValueError:
        return False
    return True


def _slug(project: Path) -> str:
    """The platform's session-folder name, spelled as the platform spells it
    (2.1.336, Linux, measured on the first real smoke run; ORCH-310): the
    driver's own ``platform_slug`` -- the one spelling of the rule,
    e2e-smoke-owed-C1-6 -- so the stand-in names its folders exactly as the
    driver measures them, and every try directory of the tier
    (``p<nn>_<name>.<try>``) lands under the folder name a real run makes."""
    from tests.e2e.probe import platform_slug

    return platform_slug(project)


def _plugin_py() -> Path:
    return Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py"


def _result(extra: dict, result: str, is_error: bool) -> dict:
    return {
        "result": result,
        "subtype": "success" if not is_error else "error",
        "is_error": is_error,
        "num_turns": 0,
        "total_cost_usd": 0.0,
        "permission_denials": [],
        **extra,
    }


def _parse(argv):
    parser = argparse.ArgumentParser(prog="e2e_smoke_world.py", description=__doc__)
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
    parser.add_argument("--disallowedTools", dest="disallowedTools", default="")
    parser.add_argument("--claude-home", dest="claude_home", default="")
    # The driver's system-prompt addition for a leg whose probe names one
    # (ORCH-313): the world takes the flag as the platform's binary does
    # and answers nothing of it -- the double's answer is the plan's.
    parser.add_argument("--append-system-prompt", dest="append_system_prompt",
                        default="")
    parser.add_argument("--strict-mcp-config", action="store_true")
    known, _rest = parser.parse_known_args(argv)
    return known




def _write_lines(path: Path, lines: list) -> None:
    with open(path, "a", encoding="utf-8") as handle:
        for record in lines:
            handle.write(json.dumps(record) + "\n")


if __name__ == "__main__":
    sys.exit(main())
