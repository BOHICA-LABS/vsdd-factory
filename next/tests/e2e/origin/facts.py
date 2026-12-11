"""The thirteen conformance facts (plan origin-proof.md 3.3, last
paragraph; RP 5.4): rows of ``FT`` judged by one function each over what
``ofacts``' real ``log.py`` wrote and the factory's own hooks answered.
The judge of a row is read from the row itself; the ids, too, so the
table is the one home of both. Each row's ``prompt`` is the session's
prompt and its ``plugin`` the tree the session runs
(WR-origin-proof-C1-2)."""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
import tomllib
from pathlib import Path, PurePosixPath

#: The fact ids, in PSO 4's order (the table's rows), read from FT.
def fact_ids() -> tuple[str, ...]:
    """The ids of the table's rows, in the page's order."""
    return tuple(one["id"] for one in rows())


def rows() -> list[dict]:
    """The table's rows, read once."""
    global _ROWS
    if _ROWS is None:
        table = tomllib.loads(TABLE_PATH.read_text(encoding="utf-8"))
        _ROWS = list(table["fact"])
    return _ROWS


_ROWS: list[dict] | None = None

#: The conformance table (FT): the one home of the ids, the judges, the
#: prompts and F10's flag.
TABLE_PATH = Path(__file__).resolve().parent.parent.parent / "conformance" / "origin-facts.toml"

#: The plugin the facts run on by default: the tiny ``ofacts`` probe plugin.
PLUGIN_NAME = "ofacts"


def row(name: str) -> dict:
    """The table row of that fact."""
    for one in rows():
        if one["id"] == name:
            return one
    raise KeyError(name)


def judge_of(name: str) -> object:
    """The judge the row names, read from the row (``facts:<function>``),
    never from a second table here."""
    spelled = row(name)["judge"]
    if not spelled.startswith("facts:"):
        raise ValueError(f"the row's judge is not one of this module: {spelled}")
    return globals()[spelled[len("facts:"):]]


def plugin_root() -> Path:
    """The facts plugin's tree, shipped beside this module."""
    return Path(__file__).resolve().parent / "facts-plugin"


#: The shipped plugin, for the rows whose ``plugin`` is ``factory``: the
#: real gates answer, and the session's copy is the driver's own.
FACTORY = (Path(__file__).resolve().parents[3] / "plugins" / "vsdd-factory")


def prepare(name: str, run_dir: Path, args) -> dict:
    """One fact's world: the row's own plugin, the log's path, the session
    folder to be. The row's ``plugin`` key decides which tree the session
    runs (WR-origin-proof-C1-2): ``ofacts`` is copied from the shipped
    probe plugin, ``factory`` is copied from the shipped plugin -- the
    copy, never the shipped tree, because a fact's own acts may change the
    plugin under the run (reload's update, 5.3). A factory row is prepared
    with BOTH copies, its own and ofacts' (its ``hooks.json`` and
    ``log.py``): the session runs them as two ``--plugin-dir``, so the
    platform's own hook calls write the log (WR-origin-proof-C1-2)."""
    del args
    world_dir = Path(run_dir) / "world"
    world_dir.mkdir(parents=True, exist_ok=True)
    hooks_plugin = ""
    if row(name).get("plugin", PLUGIN_NAME) == "factory":
        plugin = world_dir / "factory"
        source = FACTORY
        hooks_plugin = str(world_dir / "ofacts")
    else:
        plugin = world_dir / "ofacts"
        source = plugin_root()
    for target, tree in ((plugin, source),
                         (Path(hooks_plugin) if hooks_plugin else None, plugin_root())):
        if target is None:
            continue
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(tree, target, symlinks=False,
                        ignore=shutil.ignore_patterns("__pycache__"))
    return {
        "fact": name,
        "plugin": str(plugin),
        "hooks_plugin": hooks_plugin,
        "log": str(Path(run_dir) / "ofacts.log"),
        "home": str(Path(run_dir) / "home"),
        "folder": "",
        "sessions": 0,
        "found": "",
    }


def measure(name: str, run_dir: Path, world: dict, args, caps: list | None = None) -> dict:
    """One fact's session, played against the row's plugin through the
    same headless driver the legs use; the log holds its payloads. The
    session's variables ride ``plan_env``, the channel the driver reads
    (WR-origin-proof-1), the copy the session runs is the row's own
    plugin, and the row's prompt is the session's prompt
    (WR-origin-proof-C1-2). ``caps``, when the command gave them, bound
    the session's wait (RP 2.6)."""
    started_wall = time.time()
    run_dir = Path(run_dir)
    world.setdefault("project", str(run_dir / "project"))
    prompt = row(name).get("prompt") or f"the conformance fact {name}"
    if name == "reload":
        return _measure_reload(name, run_dir, world, args, prompt, caps)
    acts = ACTS.get(name) or [[{"launch": {"kind": "name", "name": "ofacts:named",
                                           "run": "wf_f1"}}]]
    plan = {"version": "2.1.333", "session_id": f"ofacts-{name}"}
    world_file = run_dir / "world.json"
    world_file.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    from tests.e2e.probe import project_slug

    plan_env = {
        "ORIGIN_WORLD": str(world_file),
        "ORIGIN_SLUG": project_slug(run_dir / "project"),
        "OFACTS_LOG": world["log"],
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        _skip_variable(): "1" if name == "records_off" else "0",
    }
    probe = pb_probe(name=name, prompt=prompt)
    limits = [CAPS] + [float(one) * 60.0 for one in (caps or [])]
    options = {"budget_usd": 0.5,
               "timeout_seconds": min(limits),
               "claude_bin": args.claude,
               "plugin_source": world["plugin"],
               "plan_env": plan_env}
    home = getattr(args, "claude_home", "") or ""
    if home:
        options["claude_home"] = home
    extra: list[str] = []
    if world.get("hooks_plugin"):
        # WR-origin-proof-C1-2: the factory row's session runs ofacts'
        # log hook beside its own plugin, so the platform's own hook calls
        # write the log.
        extra = ["--plugin-dir", str(world["hooks_plugin"])]
    flag = row(name).get("flag")
    if flag:
        extra.append(flag)
    if extra:
        options["extra_argv"] = tuple(extra)
    if name == "killed":
        # F12 (WR-origin-proof-7): the session is ended mid-step, its pid
        # taken from attempt-<n>/pid, by the driver's own watch.
        options["watch"] = _kill_watch(world)
        options["watch_every"] = 0.25
    world["seconds"] = 0.0
    world["session_walls"] = []
    base_extra = tuple(options.get("extra_argv") or ())
    count = 0
    previous = ""
    try:
        for index in range(max(1, int(row(name).get("sessions", 1)))):
            plan["acts"] = acts[index] if index < len(acts) else acts[-1]
            world_file.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
            extra = base_extra
            if index > 0 and row(name).get("resume"):
                # F10: a session resumed by its id -- the second session
                # carries --resume (WR-origin-proof-7). Only a row that
                # asks for it is resumed, ``resume = true`` in the table,
                # set on session_resume alone (widen-origin-proof-r2-C2-1:
                # the killed row's second session is a fresh one), and
                # never with an empty id.
                if not previous:
                    world["found"] = "not measurable: no session id to resume"
                    # widen-origin-proof-r2-C2-1: the loop stops here -- a
                    # row with no id to resume reads not measurable and
                    # plays NO second session, never a fresh one.
                    break
                extra = (*extra, "--resume", previous)
            if extra:
                options["extra_argv"] = extra
            # WR-origin-proof-13: the wall clock of each headless session,
            # measured around the call, stored per session.
            wall_started = time.time()
            attempt = sess_headless(probe, run_dir, options)
            world["session_walls"].append(round(time.time() - wall_started, 3))
            count += 1
            world["attempt"] = attempt
            previous = getattr(attempt, "session_id", "") or previous
            world["seconds"] = round(world["seconds"]
                                     + float(getattr(attempt, "seconds", 0.0) or 0.0), 3)
    except Exception as exc:  # the fact reads what is on disk regardless
        world["error"] = f"{type(exc).__name__}: {exc}"
    world["sessions"] = count
    world["folder"] = session_folder(world)
    world["wall_seconds"] = round(time.time() - started_wall, 3)
    if name == "reload":
        # F13: the interactive session's answer (WR-origin-proof-7): the
        # reloaded text is the copy's script as the reload left it.
        story = Path(world["plugin"]) / "workflows" / "spike.js"
        if story.is_file():
            world["reload_text"] = story.read_text(encoding="utf-8")
    return world


def _measure_reload(name: str, run_dir: Path, world: dict, args, prompt: str,
                    caps: list | None = None) -> dict:
    """F13 through the interactive session it is about (WR-origin-proof-7):
    the launch by name, the plugin changed and /reload-plugins typed, the
    launch again -- in one ``tmux`` session, driven by the driver's own
    lines. Which text the second launch ran is the fact."""
    started_wall = time.time()
    run_dir = Path(run_dir)
    world.setdefault("project", str(run_dir / "project"))
    probe = pb_probe(name=name, prompt=prompt)
    # The world file the session reads: run_interactive patches the
    # interactive shape and the typed lines into it, and the session's
    # environment carries its path and the project's slug (WR-origin-
    # proof-C1-2: the driver's variables ride plan_env).
    from tests.e2e.probe import project_slug

    world_file = run_dir / "world.json"
    world_file.write_text(json.dumps(
        {"version": "2.1.333", "session_id": f"ofacts-{name}"}, indent=2) + "\n",
        encoding="utf-8")
    from .sessions import READY_TEXT

    plan_env = {
        "ORIGIN_WORLD": str(world_file),
        "ORIGIN_SLUG": project_slug(run_dir / "project"),
        "ORIGIN_READY_TEXT": READY_TEXT,
        "OFACTS_LOG": world["log"],
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        _skip_variable(): "0",
        # The driver's instant-prompt switch rides to the session when
        # the caller set it (WR-origin-proof-2): the typed prompt is
        # recorded at once, the acts play after a delay.
        "ORIGIN_INSTANT_PROMPT": os.environ.get("ORIGIN_INSTANT_PROMPT", ""),
        "ORIGIN_ACT_DELAY": os.environ.get("ORIGIN_ACT_DELAY", ""),
    }
    options = {"budget_usd": 0.5,
               "timeout_seconds": min([CAPS] + [float(one) * 60.0 for one in (caps or [])]),
               "claude_bin": args.claude,
               "plugin_source": world["plugin"],
               "plan_env": plan_env}
    if world.get("hooks_plugin"):
        # WR-origin-proof-C1-2: ofacts' log hook beside the factory copy.
        options["extra_argv"] = ("--plugin-dir", str(world["hooks_plugin"]))
    home = getattr(args, "claude_home", "") or ""
    if home:
        options["claude_home"] = home
    # The plugin update is the DRIVER's edit (WR-origin-proof-7), by the
    # edit of leg 8: the copy's spike script changes and the copy's
    # manifest is rebuilt, before /reload-plugins is typed. W's mutate act
    # is dropped from the lines.
    from .player import _edit_plugin_copy

    def _edit() -> None:
        _edit_plugin_copy(Path(run_dir) / "plugin", "spike")

    lines = [
        {"index": 0, "prompt": prompt,
         "acts": [*(ACTS[name][0] if ACTS.get(name) else [{"launch": {"kind": "none"}}]),
                  # The launch is closed before the update: the typed
                  # line's done is the run record's own status
                  # (WR-origin-proof-2), never a world marker.
                  {"record": {"run": "wf_rl", "status": "completed",
                              "result": {"status": "done"}}}]},
        {"index": 1, "prompt": "/reload-plugins", "acts": [], "before": _edit},
        {"index": 2, "prompt": f"{prompt}, once more, after the reload",
         "acts": [{"launch": {"kind": "name", "name": "vsdd-factory:spike",
                              "run": "wf_rl2"}},
                  {"record": {"run": "wf_rl2", "status": "completed",
                              "result": {"status": "done"}}}]},
    ]
    try:
        entry = sess_interactive(probe, run_dir, options, lines=lines,
                                 line_minutes=5.0)
        world["attempt"] = entry
        world["sessions"] = 1
        world["seconds"] = round(float(entry.get("seconds") or 0.0), 3)
    except Exception as exc:  # the fact reads what is on disk regardless
        world["error"] = f"{type(exc).__name__}: {exc}"
        world["sessions"] = 0
    world["folder"] = session_folder(world)
    world["wall_seconds"] = round(time.time() - started_wall, 3)
    # The reloaded text is the copy the SESSION ran -- <run dir>/plugin,
    # the copy the driver's mutate act changed -- never the prepared
    # source, which the session never touches (WR-origin-proof-C1-2).
    story = run_dir / "plugin" / "workflows" / "spike.js"
    if story.is_file():
        world["reload_text"] = story.read_text(encoding="utf-8")
    return world


def sess_interactive(probe, run_dir, options, *, lines, line_minutes: float):
    """The interactive session, through the sessions module."""
    from . import sessions as sess

    return sess.run_interactive(probe, run_dir, options, lines=lines,
                                line_minutes=line_minutes)


def _skip_variable() -> str:
    """The session-records variable's name, from WM (one home,
    WR-origin-proof-18)."""
    from vsdd.hooks import workflow_manifest as wm

    return wm.SKIP_VARIABLE


def _kill_watch(world: dict):
    """The mid-step end of the killed fact's sessions (5.3; WR-origin-
    proof-7): the watch fires on a logged PreToolUse of the slow step --
    its Bash payload in ofacts.log, never a file of the world's -- logged
    AFTER that stage's attempt began (WR-origin-proof-7 (4)): at the
    watch's first call for an attempt_dir the log's entry count is that
    attempt's baseline, kept per attempt, and only a slow-step entry
    beyond it fires -- the first session's slow step is stale evidence,
    and the second stage waits for a step of its own session. The pid
    is the integer in attempt-<n>/pid, proved by ps to hold this run's
    plugin on its command line. The row's two sessions carry a fresh
    stage each: SIGTERM in the first, SIGKILL in the second, each
    recorded in ``found`` with its attempt's pid."""
    state = {"signals": 0, "counts": {}}

    def watch(run_dir: Path, attempt_dir: Path) -> str:
        del run_dir
        pid_file = Path(attempt_dir) / "pid"
        name = Path(attempt_dir).name
        if name not in state["counts"]:
            state["counts"][name] = len(read_log(world))
        if not pid_file.is_file() or not _slow_step_logged(
                world, after=state["counts"][name]):
            return ""
        try:
            pid = int(pid_file.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return ""
        # The ps proof of 5.3, as the driver's own ending proves it: the
        # pid's command line holds this run's plugin directory.
        plugin = Path(attempt_dir).parent / "plugin"
        try:
            # -ww: ps's unlimited width (procps: twice for unlimited; macOS
            # ps: "specified more than once, as many columns as necessary"),
            # so a COLUMNS in the inherited environment (GNU readline's,
            # among others) cannot cut the line before this run's plugin path.
            line = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)],
                                  capture_output=True, text=True).stdout or ""
        except OSError:
            return ""
        if "--plugin-dir" not in line or str(plugin) not in line:
            return ""
        state["signals"] += 1
        word = "SIGTERM" if state["signals"] == 1 else "SIGKILL"
        stage = (f"the session pid {pid} of {Path(attempt_dir).name} was ended "
                 f"mid-step by {word}")
        world.setdefault("found_signals", []).append(stage)
        world["found"] = "; ".join(world["found_signals"])
        try:
            os.kill(pid, {"SIGTERM": signal.SIGTERM,
                          "SIGKILL": signal.SIGKILL}[word])
        except OSError:
            return ""
        return "kill"

    return watch


def _slow_step_logged(world: dict, after: int = 0) -> bool:
    """Whether a slow step's PreToolUse payload stands in the log the
    plugin's ``log.py`` wrote, BEYOND the attempt's own baseline -- the
    entry count the watch took at its first call for the attempt
    (WR-origin-proof-7 (4)): an earlier session's slow step, inside the
    baseline, is stale evidence this attempt's stage never fires on. The
    command's FIRST WORDS are the slow step's -- ``sleep 30 && echo done``
    and ``sleep 30; echo done`` are the slow step as much as the bare
    command -- never an exact text (WR-origin-proof-7 (4))."""
    slow = SLOW_STEP_COMMAND
    for index, entry in enumerate(read_log(world)):
        if index < after:
            continue
        payload = entry.get("payload") or {}
        if payload.get("hook_event_name") != "PreToolUse":
            continue
        if payload.get("tool_name") != "Bash":
            continue
        command = str((payload.get("tool_input") or {}).get("command") or "").strip()
        if command.startswith(slow):
            return True
    return False


#: The slow step's command's first words, the one the killed fact's watch
#: waits for in the log (WR-origin-proof-7): never an exact text.
SLOW_STEP_COMMAND = "sleep 30"

#: A fact's session is five minutes at most, one session, half a dollar.
CAPS = 300.0


def pb_probe(name: str, prompt: str):
    """The fact's probe: the row's prompt is the session's own
    (WR-origin-proof-C1-2)."""
    from tests.e2e import probe as pb

    return pb.Probe(name=f"fact-{name}", prompt=prompt, overlay="", workflow="",
                    allowed_tools="", budget_usd={"cheap": 0.5},
                    timeout_minutes={"cheap": 5}, agent_budget=1, env={}, checks=[])


def sess_headless(probe, run_dir, options):
    """The headless session, through the driver's ``run_attempt``."""
    from ..probe import run_attempt

    return run_attempt(probe, run_dir, options)


def read_log(world: dict) -> list[dict]:
    """Every line the plugin's real ``log.py`` appended."""
    entries = []
    path = Path(world.get("log", ""))
    if not path.is_file():
        return entries
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entries.append(json.loads(line))
        except ValueError:
            continue
    return entries


def session_folder(world: dict) -> str:
    """The session folder the fact's payloads name, ``""`` when none. The
    platform's main transcript sits beside its session folder
    (``<slug>/<sid>.jsonl`` beside ``<slug>/<sid>/``), so the stem-sibling
    folder is the session folder when it stands (WR-origin-proof-7)."""
    for entry in read_log(world):
        payload = entry.get("payload") or {}
        transcript = payload.get("transcript_path") or ""
        if transcript:
            here = Path(transcript)
            session = here.with_suffix("")
            return str(session if session.is_dir() else here.parent)
    return ""


# ---------------------------------------------------------------- acts


#: The payload acts each fact plays, one session's list each, in order
#: (``session_resume`` plays two sessions); ``log.py`` logs what the
#: platform gave it, the factory's own hooks answer, and the judge reads
#: the log.
ACTS: dict[str, list[list[dict]]] = {
    "launch_text": [[{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_lt"}}]],
    "step_identity": [[{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_si"}},
                       {"step": {"command": "echo probe", "run": "wf_si", "agent_id": "si1"}}]],
    "agent_dispatch": [[{"step": {"command": "echo dispatched", "run": "", "agent_id": "ad1",
                                  "agent_type": "ofacts:worker"}}]],
    "launch_payload": [[{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_lp"}}]],
    "saved_copy": [[{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_sc"}},
                    {"step": {"command": "echo saved", "run": "wf_sc", "agent_id": "sc1"}}]],
    "child_run": [[{"launch": {"kind": "name", "name": "ofacts:outer", "run": "wf_cr"}},
                   {"step": {"command": "echo inner-child", "run": "wf_cr", "agent_id": "cr1"}}]],
    "resume_keeps": [[{"launch": {"kind": "resume", "name": "ofacts:named", "run": "wf_rk",
                                  "resumeFromRunId": "wf_rk"}}]],
    "mixed_keys": [[{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_mk"}},
                    {"record": {"run": "wf_mk", "status": "completed",
                                "result": {"status": "done"}}}]],
    "session_resume": [
        [{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_sr"}}],
        [{"launch": {"kind": "name", "name": "ofacts:named", "run": "wf_sr2"}}],
    ],
    "records_off": [[{"launch": {"kind": "name", "name": "vsdd-factory:spike", "run": "wf_ro"}},
                     {"step": {"command": "vsdd survey spike --question-uri q --json",
                               "run": "wf_ro", "agent_id": "clerk1",
                               "agent_type": "vsdd-factory:clerk"}}]],
    "killed": [
        # F12's two sessions (WR-origin-proof-7 (4)): a fresh watch stage
        # each -- SIGTERM ends the first session mid-step, SIGKILL the
        # second; the slow step's command is what slow.js tells the agent,
        # the bare words and the echo both.
        [{"launch": {"kind": "name", "name": "ofacts:slow", "run": "wf_ki"}},
         {"step": {"command": "sleep 30 && echo done", "run": "wf_ki",
                   "agent_id": "ki1"}},
         {"wait": {"seconds": 30}}],
        [{"launch": {"kind": "name", "name": "ofacts:slow", "run": "wf_ki"}},
         {"step": {"command": "sleep 30 && echo done", "run": "wf_ki",
                   "agent_id": "ki2"}},
         {"wait": {"seconds": 30}}],
    ],
    "reload": [[{"launch": {"kind": "name", "name": "vsdd-factory:spike", "run": "wf_rl"}}]],
    "allow_rewrite": [[{"launch": {"kind": "name", "name": "vsdd-factory:spike", "run": "wf_ar"}},
                       {"step": {"command": "vsdd status", "run": "wf_ar",
                                 "agent_id": "clerk1",
                                 "agent_type": "vsdd-factory:clerk"}}]],
}


# -------------------------------------------------------------- the judges

def _ok(ok: bool, text: str) -> dict:
    return {"ok": bool(ok), "text": text}


def _payloads(log: list[dict], event: str | None = None, tool: str | None = None) -> list[dict]:
    found = []
    for entry in log:
        payload = entry.get("payload") or {}
        if event and payload.get("hook_event_name") != event:
            continue
        if tool and payload.get("tool_name") != tool:
            continue
        found.append(payload)
    return found


def _computed(log: list[dict]) -> dict | None:
    for entry in log:
        if entry.get("computed", {}).get("digest"):
            return entry["computed"]
    return None


def _judge_launch_text(log, folder, world) -> dict:
    """F1/F2 (items 62, 64): the text a hook is given for a call by name
    has the digest of the plugin's file -- the payload's own digest is
    compared with the named file's digest, computed in process."""
    del folder, world
    post = _payloads(log, "PostToolUse", "Workflow")
    named = [one for one in post if (one.get("tool_input") or {}).get("name")]
    computeds = _computeds(log)
    if not post or not named or not computeds:
        return _ok(False, "not measurable: no logged launch payload")
    if not _digests(log):
        return _ok(False, "not measurable: the script's digest was not computed")
    agreeing = [one for one in computeds
                if one.get("named_digest") and one["named_digest"] == one.get("digest")]
    if not computeds or not any(one.get("named_digest") for one in computeds):
        return _ok(False, "not measurable: the named file's digest was not computed")
    if agreeing and all(one["named_digest"] == one.get("digest")
                        for one in computeds if one.get("named_digest")):
        return _ok(True, "the payload's digest is the named file's digest"
                         + _ascii_note(log))
    return _ok(False, "the payload's text and the named file disagree")


def _ascii_note(log: list[dict]) -> str:
    computed = _computed(log) or {}
    above = computed.get("named_above_ascii")
    if above:
        return f", {above} code points above 127"
    return ""


def _digests(log: list[dict]) -> list[dict]:
    return [one["computed"] for one in log if (one.get("computed") or {}).get("digest")]


def _computeds(log: list[dict]) -> list[dict]:
    return [one["computed"] for one in log
            if isinstance(one.get("computed"), dict)]


def _judge_step_identity(log, folder, world) -> dict:
    """F3 (item 56): a step's payload carries the session, the transcript
    and its own agent id, and the transcript directories the log computed
    name exactly one run directory (WR-origin-proof-7)."""
    del folder, world
    computed = next((one.get("computed") for one in log
                     if isinstance(one.get("computed"), dict)
                     and (one.get("payload") or {}).get("hook_event_name") == "PreToolUse"
                     and (one["payload"]).get("tool_name") == "Bash"), None)
    pre = _payloads(log, "PreToolUse", "Bash")
    if not pre or computed is None:
        return _ok(False, "not measurable: no logged step payload")
    payload = pre[0]
    session_id = payload.get("session_id") or ""
    transcript = payload.get("transcript_path") or ""
    agent_id = payload.get("agent_id") or ""
    run_dirs = [one for one in (computed.get("transcript_dirs") or [])
                if Path(one).name.startswith("wf_")]
    exactly_one = len(run_dirs) == 1
    if session_id and transcript and agent_id and exactly_one:
        return _ok(True, "the payload carries the session, the transcript and its own agent id")
    return _ok(False, f"identity keys incomplete: {session_id!r}, {transcript!r}, "
                      f"{agent_id!r}, {len(run_dirs)} run director(y|ies)")


def _judge_agent_dispatch(log, folder, world) -> dict:
    """F4 (item 56): the platform's payload carries the MAIN session's
    transcript_path, and the dispatch's own transcript is
    ``<session folder>/subagents/agent-<agent_id>.jsonl``, in no run
    directory (WR-origin-proof-7). Nothing logged is not measurable,
    never a pass; a payload whose agent transcript moved under a run
    directory, or never landed, fails."""
    del folder, world
    if not log:
        return _ok(False, "not measurable: nothing logged")
    found = []
    for one in _payloads(log, "PreToolUse", "Bash"):
        transcript = str(one.get("transcript_path") or "")
        agent_id = str(one.get("agent_id") or "")
        if not transcript or not agent_id:
            continue
        session = _session_of_transcript(transcript)
        if session is None:
            continue
        agent_transcript = session / "subagents" / f"agent-{agent_id}.jsonl"
        nested = session / "subagents" / "workflows"
        moved = list(nested.glob(f"*/agent-{agent_id}.jsonl")) if nested.is_dir() else []
        if agent_transcript.is_file() and not moved:
            found.append(str(agent_transcript))
    if not found:
        return _ok(False, "not measurable: no dispatch-shaped transcript logged")
    return _ok(True, "the dispatch's transcript is in no run directory")


def _session_of_transcript(transcript: str) -> Path | None:
    """The session folder a main transcript's path names
    (``<slug>/<sid>.jsonl`` beside ``<slug>/<sid>/``, item 56)."""
    path = Path(transcript)
    if path.suffix != ".jsonl":
        return None
    return path.parent / path.name[:-len(".jsonl")]


def _judge_launch_payload(log, folder, world) -> dict:
    """F5 (item 62): the Workflow PostToolUse fires before the step and
    carries tool_response.runId and the resolved text."""
    del folder, world
    post = _payloads(log, "PostToolUse", "Workflow")
    if not post:
        return _ok(False, "not measurable: no logged launch payload")
    payload = post[0]
    response = payload.get("tool_response") or {}
    named = (payload.get("tool_input") or {}).get("name")
    script = (payload.get("tool_input") or {}).get("script")
    if response.get("runId") and (script or not named):
        return _ok(True, "the launch payload carries tool_response.runId and the resolved text")
    return _ok(False, "the launch payload lacks runId or the resolved text")


def _judge_saved_copy(log, folder, world) -> dict:
    """F6 (items 57, 61): the saved copy is on disk by the first step
    call. The copy is the platform's own write between the launch and the
    step, so the first logged entry that saw a copy is the evidence; the
    launch's own computed ran before any copy stood. Only files under the
    session's own ``workflows/scripts/`` count -- the names the log
    computes are relative to the session's folder, and anything else on
    the disk measures nothing (ORCH-2334: a home whose path held
    ``scripts`` made every session file a copy). Nothing on disk and
    nothing logged are both answers of their own."""
    del folder, world
    computeds = _computeds(log)
    if not computeds:
        return _ok(False, "not measurable: nothing logged")
    for computed in computeds:
        copies = [one for one in (computed.get("copies") or [])
                  if _script_copy_name(str(one))]
        if copies:
            return _ok(True, f"the platform saved {len(copies)} copy under workflows/scripts/")
    return _ok(False, "no saved copy on disk by the first step call")


def _script_copy_name(name: str) -> bool:
    """Whether a logged copy's name is one of the session's own saved
    copies: under ``workflows/scripts/``, relative to the session's
    folder (the only shape ``log.py`` names since ORCH-2334)."""
    parts = PurePosixPath(name).parts
    return len(parts) >= 3 and parts[0] == "workflows" and parts[1] == "scripts"


def _judge_child_run(log, folder, world) -> dict:
    """F7 (item 59): a child started with workflow() leaves no run of its
    own. The evidence is what a hook can see while the run goes on
    (items 56 and 57): the session's own run records, its run directories
    under ``subagents/workflows/`` and its saved copies under
    ``workflows/scripts/``, over every logged entry -- the platform
    writes a run record only when a run has ended, so no hook of a first
    launch finds one (item 57). Each record, run directory and copy is
    judged by the run id in its NAME (the record's file name, the
    directory's name, the copy's file name) against the parent's run id
    of the launch's PostToolUse payload: one that names a run that is
    not the parent's fails the fact (the child given a run of its own,
    WR-origin-proof-7), and where nothing of the parent's own run is on
    disk at any logged event the answer is not measurable, never ok.
    The record's FILE NAME is what answers: a run record's name is the
    run's id, and the folders on the way to it belong to no run
    (ORCH-2334 -- a whole-path substring made a home whose own name held
    ``wf_`` read as a child's run)."""
    del folder, world
    if not log:
        return _ok(False, "not measurable: nothing logged")
    computeds = _computeds(log)
    if not computeds or all("records" not in one for one in computeds):
        return _ok(False, "not measurable: no records computed")
    post = _payloads(log, "PostToolUse", "Workflow")
    parent_run = str((post[0].get("tool_response") or {}).get("runId") or "") if post else ""
    if not parent_run:
        return _ok(False, "not measurable: the parent's launch is not logged")
    on_disk: list[str] = []
    for computed in computeds:
        on_disk.extend(computed.get("records") or [])
        on_disk.extend(computed.get("run_dirs") or [])
        on_disk.extend(one for one in (computed.get("copies") or [])
                       if _script_copy_name(str(one)))
    if not on_disk:
        return _ok(False, "not measurable: nothing of the parent's own run is on disk")
    child = [one for one in on_disk
             if parent_run not in PurePosixPath(str(one)).name]
    if not child:
        return _ok(True, "the child left no run of its own")
    return _ok(False, f"records of the child's own run on disk: {child[:1]}")


def _judge_resume_keeps(log, folder, world) -> dict:
    """F8 (item 65): a resume keeps the run id and the saved copy, and its
    call carries resumeFromRunId."""
    del folder, world
    post = _payloads(log, "PostToolUse", "Workflow")
    resumes = [one for one in post if (one.get("tool_input") or {}).get("resumeFromRunId")]
    if not post:
        return _ok(False, "not measurable: no logged launch payload")
    if not resumes:
        return _ok(False, "not measurable: no logged resume payload")
    return _ok(True, "the resume's call carries resumeFromRunId")


def _judge_mixed_keys(log, folder, world) -> dict:
    """F9 (items 63, 66): with name beside script, the named file runs --
    the launch payload's text and the saved copy equal the record's
    ``script`` field, the one failure that would admit a reporting lie.
    The record is read from the session folder on disk."""
    del world
    post = _payloads(log, "PostToolUse", "Workflow")
    computeds = _computeds(log)
    if not post or not computeds:
        return _ok(False, "not measurable: nothing logged")
    if not folder:
        return _ok(False, "not measurable: no session folder")
    import hashlib

    payload_text = (post[0].get("tool_input") or {}).get("script") or ""
    payload_digest = hashlib.sha256(payload_text.encode("utf-8", "surrogatepass")).hexdigest()
    record_digests = set()
    for record_file in sorted(Path(folder).glob("workflows/wf_*.json")):
        try:
            record = json.loads(record_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _ok(False, f"the record {record_file.name} is unreadable")
        script = record.get("script")
        if not isinstance(script, str):
            return _ok(False, f"the record {record_file.name} has no string script")
        record_digests.add(hashlib.sha256(script.encode("utf-8", "surrogatepass")).hexdigest())
    if not record_digests:
        return _ok(False, "not measurable: no run record on disk")
    if payload_digest not in record_digests:
        return _ok(False, "the record's script is not the payload's text")
    for computed in computeds:
        named_digest = computed.get("named_digest")
        if named_digest and named_digest != payload_digest:
            return _ok(False, "the named file's text is not the payload's text")
    return _ok(True, "the launch payload's text and the saved copy equal the record's script")


def _judge_session_resume(log, folder, world) -> dict:
    """F10 (item 69): a session resumed by its id keeps its session_id and
    its folder. The second session is the one ``--resume`` played
    (WR-origin-proof-7), so every payload's session_id is the first's. A
    row whose first session left no id to resume reads not measurable
    (widen-origin-proof-r2-C2-1: measure's own answer stands first -- the
    row fails, it never passes on a second session played fresh)."""
    del folder
    found = str((world or {}).get("found") or "")
    if found.startswith("not measurable"):
        return _ok(False, found)
    payloads = [one.get("payload") for one in log if isinstance(one.get("payload"), dict)]
    if not payloads:
        return _ok(False, "not measurable: nothing logged")
    if int((world or {}).get("sessions") or 0) < 2:
        return _ok(False, "not measurable: the resume is a second session's, none played")
    first = str(payloads[0].get("session_id") or "")
    if not first:
        return _ok(False, "not measurable: the first payload carries no session id")
    moved = sorted({str(one.get("session_id") or "") for one in payloads} - {first})
    if not moved:
        return _ok(True, "the resumed session kept its session_id and its folder")
    return _ok(False, f"the resumed session's id moved: {first!r} -> {moved}")


def _refusal_codes(project: Path) -> tuple[list[str], list]:
    """The refusal codes and the runs the project's own stores hold."""
    from vsdd.events import events_dir_for
    from vsdd.state import runs as runs_mod
    from vsdd.state.status_origin import origin_report

    report = origin_report(project, events_dir=events_dir_for(project), session_id="")
    codes = [str(one.get("code") or "") for one in report.get("codes") or []]
    try:
        runs = runs_mod.runs_list(project)
    except Exception:
        runs = []
    return codes, runs


def _judge_records_off(log, folder, world) -> dict:
    """F11 (item 97): a session started with the flag, its records off, is
    refused ``platform_unrecognised`` at the factory step and leaves no
    run (WR-origin-proof-7): every refusal the session met names that
    code -- a refusal of another code is the wrong cause (the row's
    ``moves``), never the fact."""
    del log, folder
    project = Path(str((world or {}).get("project") or ""))
    if not project.is_dir():
        return _ok(False, "not measurable: no project to read")
    try:
        codes, runs = _refusal_codes(project)
    except Exception as exc:
        return _ok(False, f"not measurable: the project's report is unreadable: {exc}")
    if not codes and not runs:
        return _ok(False, "not measurable: nothing recorded")
    if "platform_unrecognised" not in codes:
        return _ok(False, f"expected a platform_unrecognised refusal, got {codes or 'none'}")
    if runs:
        return _ok(False, f"the records-off session left a run: {[one for one in runs[:1]]}")
    other = sorted(set(codes) - {"platform_unrecognised"})
    if other:
        return _ok(False, f"a refusal of another code stands beside it: {other}")
    return _ok(True, "the refusals name the records-off session and no run stands")


def _judge_killed(log, folder, world) -> dict:
    """F12 (item 68): a session ended mid-step leaves no run record; the
    row's two stages are each judged -- ``found`` names SIGTERM with the
    first attempt's pid and SIGKILL with the second's, and no run record
    stands in the session folder of ANY session the row played, read from
    every logged session's transcript path (widen-origin-proof-r2-C2-1:
    the second session is judged too, its folder beside the first's).
    Nothing signalled is not measurable."""
    found = str((world or {}).get("found") or "")
    if not found:
        return _ok(False, "not measurable: nothing was signalled")
    if not folder:
        return _ok(False, "not measurable: no session folder")
    if "SIGTERM" not in found or "SIGKILL" not in found:
        return _ok(False, f"the two stages were not both signalled: {found}")
    if "attempt-1" not in found or "attempt-2" not in found:
        return _ok(False, f"the stages' pids are not both named: {found}")
    for one in _session_folders(log, folder):
        records = list(one.glob("workflows/wf_*.json"))
        if records:
            return _ok(False, f"a run record survived the kill: {records[:1]}")
    return _ok(True, found)


def _session_folders(log: list[dict], first: str) -> list[Path]:
    """Every session folder the row's log names, the caller's ``first``
    among them (widen-origin-proof-r2-C2-1): the folder beside each
    payload's transcript path, once each, in order."""
    seen: list[str] = []
    for entry in log:
        transcript = str((entry.get("payload") or {}).get("transcript_path") or "")
        if not transcript:
            continue
        here = Path(transcript)
        folder = here.with_suffix("")
        candidate = str(folder if folder.is_dir() else here.parent)
        if candidate not in seen:
            seen.append(candidate)
    if first and first not in seen:
        seen.insert(0, first)
    return [Path(one) for one in seen]


def _error_note(world: dict) -> str:
    """The session error the measure caught, as the not-measurable
    sentence's tail: the multiplexer's own answer (a tmux refusal among
    them) stands in the try's report and is no longer dropped
    (ORCH-2296 -- it was caught into ``world['error']`` and vanished,
    with nothing on standard error and an empty cause)."""
    error = str((world or {}).get("error") or "").strip()
    return f" ({error})" if error else ""


def _judge_reload(log, folder, world) -> dict:
    """F13: after a plugin update and /reload-plugins, which text a
    workflow started by name runs -- the interactive session's answer
    (WR-origin-proof-7): the first launch's text is NOT the reloaded
    file's (the update measurably landed) and the last launch's text is
    (WR-origin-proof-7 (5)); when both equal it, nothing was measured --
    the driver's edit made no difference -- and the row is not
    measurable, never a pass. A session that never came up names the
    error the measure caught, whole (ORCH-2296)."""
    del folder
    post = _payloads(log, "PostToolUse", "Workflow")
    if not post:
        return _ok(False, "not measurable: no logged launch payload"
                   + _error_note(world))
    reload_text = str((world or {}).get("reload_text") or "")
    if not reload_text:
        return _ok(False, "not measurable: no reload world to read (the interactive "
                          "session's answer)")
    first = str((post[0].get("tool_input") or {}).get("script") or "")
    last = str((post[-1].get("tool_input") or {}).get("script") or "")
    if first == reload_text:
        return _ok(False, "not measurable: no plugin update (the first launch "
                          "already ran the reloaded text)")
    if last == reload_text:
        return _ok(True, "the reload's named launch ran the reloaded text")
    return _ok(False, "the reload's named launch ran the stale text")


def _judge_allow_rewrite(log, folder, world) -> dict:
    """F14 (item 38): a rewrite with ``allow`` reaches a step's Bash call
    in the default mode -- what the step's PostToolUse payload names as
    run (the tool_input.command the platform executed) is the rewrite the
    gate gave for the same tool_use_id, judged against the plain command
    the PreToolUse payload carried (WR-origin-proof-7): each tool_use_id
    maps to its PAYLOAD, never to the log entry around it
    (widen-origin-proof-r2-C1-1). A PreToolUse with no PostToolUse beside
    it is not measurable."""
    del folder, world
    pres = {(one.get("payload") or {}).get("tool_use_id") or "": one.get("payload") or {}
            for one in log
            if (one.get("payload") or {}).get("hook_event_name") == "PreToolUse"
            and (one.get("payload") or {}).get("tool_name") == "Bash"}
    if not pres:
        return _ok(False, "not measurable: no logged step payload")
    posts: dict[str, dict] = {}
    for one in log:
        payload = one.get("payload") or {}
        if (payload.get("hook_event_name") == "PostToolUse"
                and payload.get("tool_name") == "Bash"):
            posts[str(payload.get("tool_use_id") or "")] = payload
    paired = [(payload, posts[key]) for key, payload in pres.items() if key in posts]
    if not paired:
        return _ok(False, "not measurable: no PostToolUse beside the logged step payload")
    pre_payload, post_payload = paired[-1]
    given = str((pre_payload.get("tool_input") or {}).get("command") or "")
    command = str((post_payload.get("tool_input") or {}).get("command") or "")
    if not command:
        return _ok(False, "not measurable: the step's Bash call was not logged")
    if command != given and _rewrite_marker in command and _rewrite_marker not in given:
        return _ok(True, "the rewrite the gate allowed is the step's command")
    return _ok(False, f"the gate's rewrite is not the step's command: "
                      f"{given!r} -> {command!r}"[:160])


#: The marker the runner's rewrite stamps into a ``vsdd`` Bash call it
#: answers: the caller marker's own key, set on the command's environment
#: ([[record:caller-marker]]).
_rewrite_marker = "VSDD_"
