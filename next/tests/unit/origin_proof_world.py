#!/usr/bin/env python3
"""The origin probe's ``--claude`` binary: the scripted platform (plan
origin-proof.md 2, ``W``; RESOLUTIONS-proof.md 5.1).

    python -B origin_proof_world.py -p <prompt> --plugin-dir <plugin copy> ...

It reads ``$ORIGIN_WORLD`` -- a JSON file whose ``acts`` it plays in order
-- and plays each act as the platform does, through the plugin copy's real
hook commands:

- ``{"launch": {...}}``: one ``Workflow`` call (by name, inline, by path or
  a resume) whose item 62 payload goes to the copy's real ``PostToolUse``
  command (``sh <copy>/py/launch.sh hook notify``), which writes the launch
  record and, where the rule refuses, the ``origin.refused`` event;
- ``{"step": {...}}``: one step call whose item 56 payload goes to the
  real ``PreToolUse`` command; the rewritten command the hook answers is
  then run, and its output lands in the step's transcript. By the first
  step of a run the platform's saved copy is written (item 57);
- ``{"record": {...}}``: the run record is written into the session
  folder, as the platform writes it at a run's end (item 57, 65);
- ``{"wait": {...}}``: sleep until killed, so a driver can end a session
  in the middle of a run.

It builds the session folder of items 56, 57 and 65, answers ``--version``
with the version its world names, and -- for the interactive leg -- shows
the screens its world lists, in order, then the ready text. It refuses the
real ``~/.claude``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

# The world imports the product's package (vsdd, in _skip_name and the
# decision act) from the plugin copy it is given, and the driver starts
# this file through its shebang, without -B -- outside pytest nothing sets
# PYTHONDONTWRITEBYTECODE for it. The process writes no bytecode, so no
# __pycache__ is left under the copy the import read from
# (widen-origin-proof-r4-C1-1).
sys.dont_write_bytecode = True

READY_TEXT = "? for shortcuts"  # the pane's ready text the driver waits for

#: A terminal control sequence: the screen rows' answers (a cursor key,
#: a bare Enter) reach the session as control bytes, never as prompt text.
_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]")

#: The ``meta`` object's ``name``, wherever its lines stand.
_META_NAME = re.compile(r"meta\s*=\s*\{[^}]*?name:\s*['\"]([^'\"]+)['\"]", re.S)


def _ready_text() -> str:
    """The pane's ready text: the one home of the words is the driver's
    ``sessions.READY_TEXT``, which every session's environment carries."""
    return os.environ.get("ORIGIN_READY_TEXT", "")


def _skip_name() -> str:
    """The session-records variable's name, from the product's one home:
    ``WM.SKIP_VARIABLE``, imported in this process (WR-origin-proof-C2-3).
    The import needs the product's package root on the path -- the world
    file lives at ``next/tests/unit/``, the product at
    ``next/plugins/vsdd-factory/py`` -- so the anchor is looked up among
    this file's own parents (a copy of the world keeps working wherever
    it stands); a failed import is a loud failure, never a hard-coded
    spelling read instead."""
    try:
        from vsdd.hooks import workflow_manifest as wm

        return str(wm.SKIP_VARIABLE)
    except ImportError:
        pass
    for parent in Path(__file__).resolve().parents:
        root = parent / "plugins" / "vsdd-factory" / "py"
        if (root / "vsdd" / "hooks" / "workflow_manifest.py").is_file():
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            from vsdd.hooks import workflow_manifest as wm

            return str(wm.SKIP_VARIABLE)
    raise RuntimeError(
        "origin_proof_world cannot read the product's records-off variable: "
        "import vsdd.hooks.workflow_manifest failed, and no parent of "
        f"{__file__} holds plugins/vsdd-factory/py")


def _records_off() -> bool:
    """True when the session keeps no records (item 97): the driver sets
    the platform's own variable, and the world plays the shape -- no
    session folder, no transcripts, and payloads that name no transcript
    path, which is what the platform tells the hooks then. The variable's
    name is read from the product's one home, ``WM.SKIP_VARIABLE``, in
    this process (WR-origin-proof-C2-3)."""
    return os.environ.get(_skip_name()) == "1"


class RefusesRealHome(Exception):
    """Raised when the world would write into the user's real ``~/.claude``."""


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--version" in argv:
        print(f"origin-world {_plan_version(argv)} (the origin probe's scripted platform)")
        return 0
    known = _parse(argv)
    plan_path = os.environ.get("ORIGIN_WORLD", "")
    if not plan_path or not Path(plan_path).is_file():
        print(json.dumps({"subtype": "error_no_world", "is_error": True, "num_turns": 0}))
        return 1
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    # The session's own plugin is the command line's FIRST --plugin-dir
    # (WR-origin-proof-C1-2): a second copy beside it only carries hooks.
    given_dirs = [sys.argv[i + 1] for i, word in enumerate(sys.argv)
                  if word == "--plugin-dir" and i + 1 < len(sys.argv)]
    plugin = Path(given_dirs[0]) if given_dirs else Path(known.plugin_dir
                                                         or "plugins/vsdd-factory")
    project = Path.cwd()
    home = _home(known)
    try:
        _guard_real_home(home)
        # The session's id: the --session-id the command line carries, else
        # the plan's; a --resume keeps the same id, as the platform does
        # (RP 5.2, fact 1: `--resume <session-id>` continues under the same
        # ID), so the recorded id and the folder are the session's own.
        session_id = (known.session_id or known.resume
                      or plan.get("session_id") or f"origin-{secrets.token_hex(6)}")
        slug = _slug(project)
        folder = home / "projects" / slug / session_id
        if not _records_off():
            folder.mkdir(parents=True, exist_ok=True)
        # The witness of the session's own process (WR-origin-proof-C1-1):
        # what ran and what its parent is -- under the driver the session
        # is the tmux window's own command, never a login shell's child.
        try:
            import subprocess as _sp

            _done = _sp.run(["ps", "-o", "ppid=", "-p", str(os.getpid())],
                            capture_output=True, text=True)
            _ppid = _done.stdout.strip()
            _done = (_sp.run(["ps", "-o", "command=", "-p", _ppid],
                             capture_output=True, text=True)
                     if _ppid else None)
            Path(folder).with_name("session-process.json").write_text(
                json.dumps({"argv": list(sys.argv),
                            "parent": (_done.stdout.strip() if _done else "")}),
                encoding="utf-8")
        except Exception:
            pass

        # The text a by-name call resolves to is the text as the session
        # loaded it (item 64): the copy's scripts, read once at start.
        loaded = _loaded_scripts(plugin)
        if known.bg:
            result = _play_background(plan, plugin=plugin, project=project, home=home,
                                      folder=folder, session_id=session_id,
                                      prompt=known.prompt, loaded=loaded,
                                      resume=known.resume)
        elif plan.get("interactive"):
            result = _play_interactive(plan, plugin=plugin, project=project, folder=folder,
                                       session_id=session_id, loaded=loaded)
        else:
            result = play(plan, plugin=plugin, project=project, home=home, folder=folder,
                          session_id=session_id, prompt=known.prompt, loaded=loaded)
    except RefusesRealHome as exc:
        print(str(exc), file=sys.stderr)
        return 3
    result.update(plan.get("result") or {})
    # The witness the tests read (WR-origin-proof-13): the memory variable
    # the driver gave the session, seen from the session's own seat.
    result["saw_memory_variable"] = os.environ.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY", "")
    print(json.dumps(result))
    return int(plan.get("exit_code", 0))


def _loaded_scripts(plugin: Path) -> dict:
    """The copy's workflow scripts, as the session loaded them at start."""
    loaded = {}
    directory = plugin / "workflows"
    if directory.is_dir():
        for path in sorted(directory.glob("*.js")):
            loaded[path.stem] = path.read_text(encoding="utf-8")
    return loaded


def _play_background(plan: dict, *, plugin: Path, project: Path, home: Path, folder: Path,
                     session_id: str, prompt: str, loaded: dict, resume: str) -> dict:
    """A background session: the acts are played and the session ends when
    ``done`` of the run directory holds, the pid and the ending recorded.
    The driver waits for the session's own process (WR-origin-proof-2);
    where a caller names ``ORIGIN_BG_DONE`` the marker is still written."""
    result = play(plan, plugin=plugin, project=project, home=home, folder=folder,
                  session_id=session_id, prompt=prompt, loaded=loaded)
    marker = os.environ.get("ORIGIN_BG_DONE", "")
    if marker:
        done = Path(marker)
        done.parent.mkdir(parents=True, exist_ok=True)
        done.write_text(json.dumps({"session_id": session_id}), encoding="utf-8")
    return result


def _play_interactive(plan: dict, *, plugin: Path, project: Path, folder: Path,
                      session_id: str, loaded: dict) -> dict:
    """An interactive session: the trust screens are shown, then each typed
    line's acts are played and an ``ORIGIN-DONE`` marker printed. A line
    whose acts carry the driver's ``mutate`` switch changes the copy, and
    ``/reload-plugins`` is what makes the next launch read it again."""
    for text in plan.get("screens", ["trust this folder"]):
        print(text, flush=True)
        time.sleep(0.2)
    print(_ready_text() or READY_TEXT, flush=True)
    # The session's own bookkeeping spans the typed lines (WR-origin-
    # proof-2): a resume keeps the run its launch opened, so the runs'
    # mapping and the saved copies live across lines.
    state = {"saved": {}, "delay": 0.0, "runs": {}}
    planned = list(plan.get("lines", []))
    index = 0
    while index < len(planned):
        typed = sys.stdin.readline()
        if not typed.strip() and typed == "":
            break
        print(typed.strip(), flush=True)
        # The screen rows' answers (Down, Enter) reach the session as its
        # first input line: a typed line of no printable text is drained
        # -- echoed, never counted, and no planned line's acts consumed.
        audible = _ANSI_ESCAPE.sub("", typed).strip()
        if not audible:
            continue
        line = planned[index]
        index += 1
        acts = list(line.get("acts", [])) or [{"launch": {"kind": "none"}}]
        # The instant-prompt switch (WR-origin-proof-2): the typed prompt
        # is appended to the transcript as a user record AT ONCE, as a
        # platform records it, and the acts play after a delay -- the
        # answer never lands with the prompt. The typed line's own record
        # is written here; the acts' records follow it.
        instant = _instant_prompt(plan)
        typed_record = {"type": "user", "message": {"content": [
            {"type": "text", "text": typed.strip()}]}}
        if instant:
            _write_transcript(folder, [typed_record])
            time.sleep(_instant_delay())
            lines: list[dict] = []
        else:
            lines = [typed_record]
        for act in acts:
            if "launch" in act:
                _launch_act(act["launch"], plugin, project, folder, session_id, state, loaded)
            elif "step" in act:
                _step_act(act["step"], plugin, project, folder, session_id, state, lines)
            elif "record" in act:
                _record_act(act["record"], folder, state)
            elif "wait" in act:
                # The pause between a launch and its record (WR-origin-
                # proof-2): a typed line's done that does not wait for the
                # record act concludes while the world holds here.
                _wait_act(act["wait"], folder)
            elif "mutate" in act:
                _mutate_act(act["mutate"], plugin)
        if typed.strip() == "/reload-plugins" or any("mutate" in act for act in acts):
            # /reload-plugins: the scripts are read again, so the next
            # launch by name runs the text as reloaded (item 64). The
            # driver's own edit lands before the line is typed
            # (WR-origin-proof-7), so the re-read is what the next launch
            # runs.
            loaded = _loaded_scripts(plugin)
        # The line's answer: a record written AFTER the acts, whatever the
        # line was -- the typed prompt's own record is never its answer
        # (WR-origin-proof-2).
        lines.append({"type": "assistant", "message": {"content": [
            {"type": "text", "text": f"answered: {audible[:40]}"}]}})
        _write_transcript(folder, lines)
        print(f"ORIGIN-DONE {index}", flush=True)
    return {"session_id": session_id, "num_turns": 1, "subtype": "success"}


def _instant_prompt(plan: dict) -> bool:
    """The instant-prompt switch (WR-origin-proof-2): the world plan's
    ``instant_prompt``, else ``ORIGIN_INSTANT_PROMPT=1`` in the session's
    environment."""
    if plan.get("instant_prompt"):
        return True
    return os.environ.get("ORIGIN_INSTANT_PROMPT", "") == "1"


def _instant_delay() -> float:
    """The seconds the instant-prompt switch holds the acts back, so the
    answer never lands with the prompt."""
    try:
        return min(max(float(os.environ.get("ORIGIN_ACT_DELAY", "3.0")), 0.0), 30.0)
    except ValueError:
        return 3.0


def play(plan: dict, *, plugin: Path, project: Path, home: Path, folder: Path,
         session_id: str, prompt: str, loaded: dict) -> dict:
    """Play the acts in order; return the session result object."""
    lines: list[dict] = [{
        "type": "assistant",
        "message": {"content": [{"type": "text", "text": prompt or "origin"}]},
    }]
    state: dict = {"saved": {},  # run -> text, for the saved copies (item 57)
                   "delay": float(plan.get("delay_posttooluse") or 0.0)}
    for act in plan.get("acts", []):
        if "launch" in act:
            _launch_act(act["launch"], plugin, project, folder, session_id, state, loaded)
        elif "step" in act:
            _step_act(act["step"], plugin, project, folder, session_id, state, lines)
        elif "record" in act:
            _record_act(act["record"], folder, state)
        elif "mutate" in act:
            # The driver's test switch for leg 8 (PSO 3): the copy's spike
            # script changes under the run, through no symlink, and the
            # copy's manifest is rebuilt from the changed scripts.
            _mutate_act(act["mutate"], plugin)
            state["loaded_changed"] = True
        elif "wait" in act:
            _wait_act(act["wait"], folder)
        elif "sleep" in act:
            # The pause a real session takes between its turns; a driver's
            # watch fires inside it.
            time.sleep(min(float(act["sleep"].get("seconds", 1.0)), 10.0))
        elif "decision" in act:
            _decision_act(act["decision"], project)
    _write_transcript(folder, lines)
    return {"session_id": session_id, "num_turns": len(lines), "subtype": "success"}


# ---------------------------------------------------------------- acts


def _run_id(state: dict, label: str) -> str:
    """The run a launch opens, in the platform's own shape
    (WR-origin-proof-2): ``wf_<8 hex>-<3 hex>``, new per launch, never a
    name the world's acts chose. The acts name runs by a label; the world
    maps each label onto the id it generated, which the resume keeps."""
    runs = state.setdefault("runs", {})
    if label and label in runs:
        return str(runs[label])
    run = f"wf_{secrets.token_hex(4)}-{secrets.token_hex(2)[:3]}"
    if label:
        runs[label] = run
    return run


def _resolve(state: dict, label: str) -> str:
    """The generated id of a labelled run (WR-origin-proof-2): steps and
    records name the launch's run by its label."""
    runs = state.get("runs") or {}
    return str(runs.get(label, label))


def _prior_run(label: str) -> str:
    """The run of the session before this one, from the product's launch
    record of it (WR-origin-proof-2): a fresh session's resume keeps the
    run its predecessor opened. The prior session's id rides
    ``ORIGIN_PRIOR_SID``; the record is read as the JSON lines the
    recorder wrote, newest last; without one, or with no launch on the
    record, the label maps to nothing."""
    sid = os.environ.get("ORIGIN_PRIOR_SID", "")
    if not sid or not label:
        return ""
    record = (Path.cwd() / ".factory" / "local" / "hooks" / "launches"
              / f"{sid}.jsonl")
    try:
        lines = record.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("run"):
            return str(entry["run"])
    return ""


def _launch_act(spec: dict, plugin: Path, project: Path, folder: Path, session_id: str,
                state: dict, loaded: dict) -> None:
    """One Workflow call, its item 62 payload through the copy's real
    PostToolUse command. By name, the resolved text is the text as the
    session loaded it (item 64), never the file as it now stands. The
    run's id is the platform's own (WR-origin-proof-2)."""
    kind = spec.get("kind", "name")
    label = str(spec.get("run") or "")
    if kind == "resume":
        # A resume keeps the run it resumes (item 65): the label maps to
        # the id this session's play already opened, else -- a fresh
        # session resuming its predecessor -- the run of the prior
        # session's launch record, the product's own (WR-origin-proof-2),
        # else a new id is opened.
        runs = state.setdefault("runs", {})
        run = str(runs.get(label) or _prior_run(label) or "")
        if not run:
            run = _run_id(state, "")
        if label:
            runs[label] = run
    else:
        run = _run_id(state, label)
    tool_input: dict = {}
    text = spec.get("script") or ""
    if kind == "name":
        name = spec.get("name") or "vsdd-factory:spike"
        tool_input["name"] = name
        if spec.get("args"):
            tool_input["args"] = spec["args"]
        if not text:
            text = loaded.get(str(name).split(":")[-1]) or _resolved_text(plugin, str(name))
        tool_input["script"] = text
    elif kind == "resume":
        tool_input["name"] = spec.get("name") or "vsdd-factory:spike"
        tool_input["resumeFromRunId"] = _resolve(state, str(spec.get("resumeFromRunId") or run))
        if not text:
            text = loaded.get(str(tool_input["name"]).split(":")[-1]) or _resolved_text(plugin, str(tool_input["name"]))
        tool_input["script"] = text
    elif kind == "path":
        tool_input["scriptPath"] = spec.get("scriptPath") or "scripts/own.js"
        if text:
            tool_input["script"] = text
    elif kind == "none":
        return
    else:  # inline: the session's own text, resolved or not
        tool_input["script"] = text or "export const meta = {name: 'own'}\n"
    if spec.get("saved", True) and tool_input.get("script"):
        state["saved"][run] = str(tool_input["script"])
    if state.get("delay"):
        # The driver's test switch (ORCH-163; WR-origin-proof-C2-2): the
        # platform cancels the hook past its limit, so no PostToolUse line
        # is written by anyone; the run's first acceptance call (the step
        # act to follow) is what makes the late read.
        state["delay"] = 0.0
        return
    payload = {
        "session_id": session_id,
        "transcript_path": str(folder.with_name(folder.name + ".jsonl"))
        if not _records_off() else "",
        "cwd": str(project),
        "hook_event_name": "PostToolUse",
        "tool_name": "Workflow",
        "tool_input": tool_input,
        "tool_response": {"runId": run},
    }
    _hook("notify", payload, plugin, project)


def _step_act(spec: dict, plugin: Path, project: Path, folder: Path, session_id: str,
              state: dict, lines: list) -> None:
    """One step call, its item 56 payload through the copy's real
    PreToolUse command; the rewritten command is then run. A step of no
    run is an agent dispatch: its transcript is the agent's own,
    ``subagents/agent-<id>.jsonl`` beside the run directories (item 56)."""
    run = _resolve(state, str(spec.get("run") or ""))
    agent_id = spec.get("agent_id") or f"a{len(lines)}"
    if run and run in state["saved"] and not _records_off():
        _saved_copy(folder, run, state["saved"][run])
    _agent_transcript(folder, run, agent_id)
    command = spec.get("command", "vsdd status")
    last = {}
    try:
        last = json.loads(state.get("last_output") or "{}")
    except ValueError:
        last = {}
    if isinstance(last, dict):
        # The factory's own ids, seen once and kept: the survey's run id and
        # the open's ledger id are what the later steps name.
        state["run_id"] = state.get("run_id") or str(last.get("run_id") or "")
        finding_id = (last.get("finding") or {}).get("ledger_id") or last.get("ledger_id") or ""
        state["ledger_id"] = state.get("ledger_id") or str(finding_id)
        command = command.replace("{run_id}", state.get("run_id") or "")
        command = command.replace("{ledger_id}", state.get("ledger_id") or "")
    if "{finding_file}" in command:
        finding = folder / "finding.json"
        finding.write_text(state.get("last_output") or "{}\n", encoding="utf-8")
        command = command.replace("{finding_file}", str(finding))
    command = command.replace("{project}", str(project))
    # The step's command names the run the acts label; the run it gets is
    # the generated one (WR-origin-proof-2), one id across the launch
    # record and the factory's own store, as the platform holds.
    spec_label = str(spec.get("run") or "")
    if spec_label and spec_label != run:
        command = command.replace(spec_label, run)
    tool_input = {"command": command, "description": ""}
    payload = {
        "session_id": session_id,
        # The platform's own shape (WR-origin-proof-7): a step payload
        # carries the MAIN session's transcript_path, whose session folder
        # holds the run directories and the agent dispatch's transcript.
        "transcript_path": (str(folder) + ".jsonl") if not _records_off() else "",
        "cwd": str(project),
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": tool_input,
        "tool_use_id": f"tool-{agent_id}",
        "agent_id": agent_id,
        "agent_type": spec.get("agent_type")
        or ("vsdd-factory:clerk" if run else ""),
    }
    lines.append({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": f"tool-{agent_id}", "name": "Bash",
         "input": dict(tool_input)}]}})
    answer = _hook("gate", payload, plugin, project)
    rewritten, denied = _rewritten(answer, tool_input)
    if denied or not rewritten:
        lines.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": f"tool-{agent_id}",
             "is_error": True, "content": denied or "refused"}]}})
        return
    done = subprocess.run(
        ["sh", "-c", rewritten], cwd=str(project), capture_output=True, text=True,
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(plugin),
             "CLAUDE_PROJECT_DIR": str(project)},
    )
    out = (done.stdout or done.stderr)[:4000]
    if done.returncode == 0 and done.stdout:
        state["last_output"] = done.stdout
    lines.append({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": f"tool-{agent_id}",
         "is_error": done.returncode != 0, "content": out}]}})
    # The platform's own PostToolUse for the Bash call (WR-origin-proof-7):
    # what ran is the rewrite the gate gave, under the same tool_use_id.
    post = dict(payload, hook_event_name="PostToolUse",
                tool_input={"command": rewritten, "description": ""})
    _hook("notify", post, plugin, project)


def _record_act(spec: dict, folder: Path, state: dict) -> None:
    """The run record, as the platform writes it at the run's end. The
    record's run is the launch's generated id (WR-origin-proof-2)."""
    run = _resolve(state, str(spec.get("run") or "wf_unknown"))
    record = {
        "runId": run,
        "script": spec.get("script") or state["saved"].get(run, ""),
        "scriptPath": spec.get("scriptPath") or "",
        "status": spec.get("status", "completed"),
        "result": spec.get("result", {"status": "done"}),
        "agentCount": int(spec.get("agentCount", 1)),
    }
    target = folder / "workflows" / f"{run}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def _mutate_act(spec: dict, plugin: Path) -> None:
    """Leg 8's driver switch: append a comment to the copy's named script
    and rebuild the manifest with the copy's own module. Writes only under
    the run's plugin (5.3)."""
    stem = str(spec.get("script") or "spike")
    story = plugin / "workflows" / f"{stem}.js"
    story.write_text(story.read_text(encoding="utf-8") + "\n// the copy changed under the run\n",
                     encoding="utf-8")
    code = (
        "import sys, pathlib;"
        "sys.path.insert(0, sys.argv[1]);"
        "from vsdd.hooks import workflow_manifest as wm;"
        "scripts = {p.stem: p.read_bytes() for p in sorted(pathlib.Path(sys.argv[2], 'workflows').glob('*.js'))};"
        "entries, _problems = wm.entries_for(scripts);"
        "pathlib.Path(sys.argv[2], wm.MANIFEST_REL).write_text(wm.render(entries))"
    )
    subprocess.run([sys.executable, "-B", "-c", code, str(plugin / "py"), str(plugin)],
                   capture_output=True, text=True, check=False)


def _wait_act(spec: dict, folder: Path) -> None:
    """Sleep until killed; the pid file lets a driver end the session. The
    pid file stands where the fact's log stands, so the fact's killer can
    vouch for the pid before it signals (5.3)."""
    (folder / "waiting.flag").write_text("waiting\n", encoding="utf-8")
    pid_file = os.environ.get("OFACTS_LOG", "")
    if pid_file:
        Path(pid_file).parent.mkdir(parents=True, exist_ok=True)
        Path(pid_file).parent.joinpath("slow.pid").write_text(str(os.getpid()),
                                                             encoding="utf-8")
    seconds = float(spec.get("seconds", 300))
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        time.sleep(0.2)


def _decision_act(spec: dict, project: Path) -> None:
    """ORCH-165: the blocked decision a session opens for a person, through
    the product's own writer -- the one home of the record's shape. Open
    until a person settles it; the driver stops on it."""
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from vsdd.state import decisions as decisions_mod

    subject = str(spec.get("subject")
                  or str(spec.get("kind") or "blocked.spike").split(".")[-1])
    decisions_mod.decision_open(
        project,
        cycle="_standing",
        kind="blocked",
        subject=subject,
        packet=str(spec.get("note") or "the machine is blocked, reason environment"),
        reason="environment",
    )


# ------------------------------------------------------------ the hooks


def _plugin_roots(first: Path) -> list[Path]:
    """The session's plugin copies, in command-line order
    (WR-origin-proof-C1-2): the built line's own ``--plugin-dir`` first,
    the row's hook companion -- ofacts, whose ``log.py`` the platform's
    own hook calls write the log with -- after it."""
    roots = [Path(first)]
    argv = list(sys.argv)
    for index, word in enumerate(argv):
        if word == "--plugin-dir" and index + 1 < len(argv):
            candidate = Path(argv[index + 1])
            if all(candidate.resolve() != one.resolve() for one in roots):
                roots.append(candidate)
    return roots


def _hook(mode: str, payload: dict, plugin: Path, project: Path) -> dict:
    """One payload through every plugin copy's real hook command, in the
    command line's order (WR-origin-proof-C1-2): the first copy's answer
    is the gate's, the companions answer beside it -- their writes are
    the fact's log, the platform's own hook calls being the witness. The
    factory's copy hooks through ``py/launch.sh``; a probe plugin like
    ``ofacts`` wires its one hook straight to ``hooks/log.py``, whose
    answer is the allow line."""
    answer: dict = {}
    for index, root in enumerate(_plugin_roots(plugin)):
        launcher = root / "py" / "launch.sh"
        if launcher.is_file():
            command = ["sh", str(launcher), "hook", mode]
        else:
            hook_py = root / "hooks" / "log.py"
            if not hook_py.is_file():
                continue
            command = [sys.executable, "-B", str(hook_py)]
        done = subprocess.run(
            command,
            input=json.dumps(payload), capture_output=True, text=True,
            env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(root),
                 "CLAUDE_PROJECT_DIR": str(project)},
        )
        raw = done.stdout.strip()
        if not raw:
            # A refusal arrives as exit 2 and the block line on stderr: keep
            # the line, so the step's transcript says what the gate said.
            answered = {"_stderr": done.stderr.strip()[:400]} if done.stderr.strip() else {}
        else:
            try:
                answered = json.loads(raw)
            except ValueError:
                answered = {}
        if index == 0:
            answer = answered if isinstance(answered, dict) else {}
    return answer


def _rewritten(answer: dict, tool_input: dict) -> tuple[str, str]:
    """The rewritten command the gate answered, and a denial's text."""
    if not answer:
        return "", "the gate answered nothing"
    if answer.get("_stderr") and "continue" not in answer \
            and "hookSpecificOutput" not in answer:
        return "", str(answer["_stderr"])
    if answer.get("continue") is False:
        return "", str(answer.get("stopReason") or "blocked")
    specific = answer.get("hookSpecificOutput") or {}
    decision = specific.get("permissionDecision") or answer.get("permissionDecision") or ""
    if decision == "deny":
        return "", str(specific.get("permissionDecisionReason") or answer.get("reason") or "denied")
    updated = specific.get("updatedInput") or {}
    command = updated.get("command") or (answer.get("updatedInput") or {}).get("command")
    return (command or tool_input["command"]), ""


def _resolved_text(plugin: Path, name: str) -> str:
    """The text the platform resolves for a call by name: the copy's script
    for ``<plugin>:<meta>`` or ``<meta>`` (item 62)."""
    stem = name.split(":")[-1]
    path = plugin / "workflows" / f"{stem}.js"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    return f"export const meta = {{name: '{stem}'}}\n"


def _saved_copy(folder: Path, run: str, text: str) -> None:
    """The platform's saved copy of a named or inline run (item 57). The
    meta's name is parsed across lines: ``meta = {`` may open one line and
    ``name:`` sit on the next."""
    stem = "own"
    match = _META_NAME.search(text)
    if match:
        stem = match.group(1)[:40] or "own"
    path = folder / "workflows" / "scripts" / f"{stem}-{run}.js"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _agent_transcript(folder: Path, run: str, agent_id: str) -> Path:
    """The step's transcript in its run directory (item 56), or beside the
    run directories for an agent dispatch (the third fact's shape). A
    records-off session writes none of it."""
    if run:
        path = folder / "subagents" / "workflows" / run / f"agent-{agent_id}.jsonl"
    else:
        path = folder / "subagents" / f"agent-{agent_id}.jsonl"
    if _records_off():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text("", encoding="utf-8")
    return path


def _write_transcript(folder: Path, lines: list) -> None:
    if _records_off():
        return
    transcript = folder.with_name(folder.name + ".jsonl")
    with open(transcript, "a", encoding="utf-8") as handle:
        for line in lines:
            handle.write(json.dumps(line) + "\n")


# ----------------------------------------------------------- the binary


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="origin_proof_world")
    parser.add_argument("-p", "--prompt", dest="prompt", default="")
    parser.add_argument("--plugin-dir", dest="plugin_dir", default="")
    parser.add_argument("--output-format", dest="output_format", default="")
    parser.add_argument("--model", default="")
    parser.add_argument("--effort", default="")
    parser.add_argument("--max-budget-usd", dest="max_budget_usd", default="")
    parser.add_argument("--permission-mode", dest="permission_mode", default="")
    parser.add_argument("--settings", default="")
    parser.add_argument("--setting-sources", dest="setting_sources", default="")
    parser.add_argument("--allowedTools", default="")
    parser.add_argument("--strict-mcp-config", action="store_true")
    parser.add_argument("--bg", action="store_true")
    parser.add_argument("--session-id", dest="session_id", default="")
    parser.add_argument("--resume", default="")
    known, _rest = parser.parse_known_args(argv)
    return known


def _plan_version(argv: list[str]) -> str:
    """The version the world names: ``$ORIGIN_VERSION`` when the caller
    pins it, else the plan's ``version``."""
    given = os.environ.get("ORIGIN_VERSION", "")
    if given:
        return given
    path = os.environ.get("ORIGIN_WORLD", "")
    if path and Path(path).is_file():
        try:
            plan = json.loads(Path(path).read_text(encoding="utf-8"))
            return str(plan.get("version", "2.1.333"))
        except (OSError, ValueError):
            pass
    return "2.1.333"


def _home(known) -> Path:
    """The session's home: ``CLAUDE_CONFIG_DIR``, else ``~/.claude``."""
    given = os.environ.get("CLAUDE_CONFIG_DIR", "")
    if given:
        return Path(given)
    home = Path.home() / ".claude"
    if known.plugin_dir:  # a driver test without its own home fails loudly
        raise RefusesRealHome(
            f"origin_proof_world refuses the real {home}: a driver test passes "
            "--claude-home <temporary directory>"
        )
    return home


def _guard_real_home(home: Path) -> None:
    real = Path.home() / ".claude"
    if home.expanduser().resolve(strict=False) == real.resolve(strict=False):
        raise RefusesRealHome(
            f"origin_proof_world refuses to write the scripted world into the real "
            f"{real}: a driver test passes --claude-home <temporary directory>"
        )


def _slug(project: Path) -> str:
    """The platform's session-folder slug of the project: the product's
    own rule computed it, and the driver hands it over in
    ``ORIGIN_SLUG``; the import is the fallback (WR-origin-proof-18: no
    second spelling)."""
    given = os.environ.get("ORIGIN_SLUG", "")
    if given:
        return given
    root = Path(__file__).resolve().parents[2]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from tests.e2e.probe import project_slug

    return project_slug(project)


# ------------------------------------------------------- the probe tree


def probe_tree(dest, *, version: str = "9.9.9", plugin=None) -> dict:
    """A tree ``C probe shipped`` wrote and passed on (RP 5.1): the real
    runner run over a fresh directory with this module as the stand-in.
    Raises ``AssertionError`` unless the runner exits 0, and skips, naming
    ``wf-spike-discover``, while the tree holds no
    ``workflows/spike.js``. Returns the report."""
    import pytest

    root = Path(__file__).resolve().parents[2]
    if not (root / "plugins" / "vsdd-factory" / "workflows" / "spike.js").is_file():
        pytest.skip("wf-spike-discover: the tree holds no workflows/spike.js")
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    # The temporary home stands beside the tree, never in a fixed shared
    # place, and is removed when the run has ended (WR-origin-proof-21).
    home = dest.parent / f".origin-home-{secrets.token_hex(4)}"
    home.mkdir()
    del plugin
    from tests.e2e.origin import run as run_mod

    previous = os.environ.get("ORIGIN_VERSION", "")
    os.environ["ORIGIN_VERSION"] = version
    try:
        code = run_mod.main([
            "probe", "shipped", "--dir", str(dest), "--claude", str(Path(__file__).resolve()),
            "--claude-home", str(home),
        ])
    finally:
        if previous:
            os.environ["ORIGIN_VERSION"] = previous
        else:
            os.environ.pop("ORIGIN_VERSION", None)
        shutil.rmtree(home, ignore_errors=True)
    report = dest / "report.json"
    if code != 0:
        text = report.read_text(encoding="utf-8")[:400] if report.is_file() else "(no report)"
        raise AssertionError(f"C probe shipped exited {code}: the report holds {text}")
    return json.loads(report.read_text(encoding="utf-8"))


if __name__ == "__main__":
    sys.exit(main())
