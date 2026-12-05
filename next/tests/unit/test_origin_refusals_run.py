"""The dispatcher's refusal of a run command (O-RUN; plan
widen/wave-4/origin-refusals.md 7, ``rn``): the decision from the dispatcher's
own parse, the markers only, the examples by hand, a differential over the
registered commands, and the remedies run as the refused caller would."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

from tests.hooks import rule_projects
from tests.unit import story_ready
from tests.unit.caller_markers import verdict, write
from tests.unit.story_ready import run_vsdd

import pytest

WORKTREE = Path(__file__).resolve().parents[3]
PLUGIN_PY = WORKTREE / "next" / "plugins" / "vsdd-factory" / "py"
WALLS = PLUGIN_PY / "vsdd" / "policy" / "walls.toml"

STORY = "S-9.01"


def prepared(tmp_path):
    work = Path(tmp_path) / "proj"
    root = story_ready.make_project(work, story=STORY)
    rule_projects.set_kind(root, STORY, "feature")
    rule_projects.set_keys(root, "paths", source=["src/**"],
                           tests=["tests/**", "src/**/tests.rs"])
    return root


def refused(root, *args, key: str | None = None) -> tuple[int, str, str]:
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key} if key else \
        {"HOME": str(Path(root).parent)}
    code, out, err = run_vsdd(root, *args, environ=environ)
    return code, out, err


def test_shipped(tmp_path):
    """U2: a clerk step's `gate red --run` and `checkpoint --run`, through
    ``bin/vsdd``, are served; a builder's ``gate green`` too. The commands
    really run: only a refusal exits 2. Each call carries its own marker —
    the runner's reader consumes one."""
    p = rule_projects.story_project(tmp_path)
    from tests.unit.test_origin_refusals_open import launcher

    key = write(p.root, session_id=story_ready.SESSION)
    code, data, err = launcher(p.root, "gate", "red", "--story", STORY, "--run", p.run,
                               "--json", key=key)
    assert code != 2, (code, data, err)
    assert "[origin/" not in (json.dumps(data) + err), (code, data, err)
    key = write(p.root, session_id=story_ready.SESSION)
    code, data, err = launcher(p.root, "checkpoint", "story", "--run", p.run, "--json",
                               key=key)
    assert code != 2, (code, data, err)
    assert "[origin/" not in (json.dumps(data) + err), (code, data, err)
    key = write(p.root, session_id=story_ready.SESSION)
    code, data, err = launcher(p.root, "gate", "green", "--story", STORY, "--run", p.run,
                               "--json", key=key)
    assert code != 2, (code, data, err)
    assert "[origin/" not in (json.dumps(data) + err), (code, data, err)


@pytest.mark.origin_refused
def test_refused(tmp_path):
    """R2: the same callers' run command — inline, from a file, a direct
    dispatch, the main session, no origin, and no marker; on a terminal and
    after ``cd x &&``. One ``origin.refused`` each, with its fields (D36-7),
    and the state directory unchanged."""
    from tests.unit.test_origin_refusals_open import origin_events, snapshot

    root = prepared(tmp_path)
    cases = [
        (verdict("not_shipped", keys=[]), "not_shipped"),
        (verdict("not_shipped", keys=["scriptPath"]), "not_shipped"),
        (verdict("direct_dispatch"), "direct_dispatch"),
        (verdict("main_session"), "main_session"),
        (None, "unjudged"),
    ]
    for origin, code_expected in cases:
        before = snapshot(root)
        seen = len(origin_events(root))
        session = f"sess-rn-{code_expected}-{len(origin or {})}"
        key = write(root, session_id=session, origin=origin)
        code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", "--json",
                                 key=key)
        assert code == 2, (code_expected, code, err, out)
        assert f"[origin/{code_expected}]" in err, (code_expected, err)
        data = json.loads(out) if out.strip() else {}
        assert data.get("ok") is False, (code_expected, data)
        assert data.get("error", "").startswith(f"[origin/{code_expected}]"), data
        # One event, with its fields: check, code, run, command; state only
        # when a verdict came (D36-7; plan 3.3).
        assert snapshot(root) == before, code_expected
        events = origin_events(root)
        assert len(events) == seen + 1, (code_expected, events)
        event = events[-1]
        assert event["check"] == "run", event
        assert event["code"] == code_expected, event
        assert event["command"] == "gate red", event
        assert event["run"] == "r-1", event
        assert event.get("state") == (origin or {}).get("state"), event
        assert event.get("session_id", "") == session, event
    # No marker at all: a call inside a compound command, as a person or a
    # wrapper makes it. The event is written too, under the terminal
    # session's name (plan 3.3: none only without an events directory).
    (root / "x").mkdir(exist_ok=True)
    before = snapshot(root)
    seen = len(origin_events(root))
    proc = subprocess.run(
        ["/bin/sh", "-c",
         f"cd x && '{PLUGIN_PY.parent / 'bin' / 'vsdd'}' gate red --story {STORY} --run r-1"],
        capture_output=True, text=True,
        env={"HOME": str(Path(root).parent), "PATH": os.environ.get("PATH", "")},
        cwd=str(root), timeout=300,
    )
    assert proc.returncode == 2, (proc.returncode, proc.stderr)
    assert "[origin/unjudged]" in proc.stderr, proc.stderr
    assert snapshot(root) == before, "the no-marker refusal wrote state"
    events = origin_events(root)
    assert len(events) == seen + 1, events
    event = events[-1]
    assert event["check"] == "run" and event["code"] == "unjudged", event
    assert event["command"] == "gate red" and event["run"] == "r-1", event
    assert "state" not in event, event
    assert event.get("session_id", "") == "terminal", event
    # ... and the command alone is admitted (the remedy of the message): no
    # event, the gate's own answer.
    key = write(root, session_id=story_ready.SESSION)
    seen = len(origin_events(root))
    code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", "--json",
                             key=key)
    assert "[origin/" not in (out + err), (code, out, err)
    assert len(origin_events(root)) == seen, "an admitted call wrote an event"


@pytest.mark.origin_refused
def test_no_marker(tmp_path):
    """5.1: a key with no file and a corrupt marker are ``unjudged``, exit 2;
    the state of the project is not the refusal's business."""
    root = prepared(tmp_path)
    code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", "--json",
                             key="no-such-key-01")
    assert code == 2, err
    assert "[origin/unjudged]" in err, err
    # A marker file that carries no session_id is corrupt, and refused.
    directory = root / ".factory" / "local" / "hooks" / "calls"
    directory.mkdir(parents=True, exist_ok=True)
    corrupt = directory / "abcd0123abcd0123.json"
    corrupt.write_text(json.dumps({"key": "abcd0123abcd0123"}), encoding="utf-8")
    code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", "--json",
                             key="abcd0123abcd0123")
    assert code == 2, (code, err)
    assert "[origin/unjudged]" in err, err


def test_not_run(tmp_path):
    """U5: no marker, any caller — commands that open and advance no run are
    not judged; a person's decide carries its ``--run`` behind ``--``."""
    root = prepared(tmp_path)
    for args in (
        ("status", "--json"),
        ("doctor", "--json"),
        ("gate", "spec", "--only", "prd", "--json"),
        ("gate", "plan", "--story", STORY, "--json"),
        ("status", "--fix", "--json"),
        ("report", "debt", "--json"),
    ):
        code, out, err = refused(root, *args)
        assert "[origin/" not in (out + err), (args, out, err)
        # doctor names its selftest cases by their codes when the launcher
        # cannot run on the machine; that is no refusal of the command, and
        # a store refusal would carry the [origin/ tag banned above
        if args[0] != "doctor":
            assert "not_shipped_run" not in (out + err), (args, out, err)
    (root / "q.md").write_text("what is the plan?\n", encoding="utf-8")
    code, out, err = refused(root, "spike", "open", "--question-file", "q.md", "--json")
    assert "[origin/" not in (out + err), (out, err)
    code, out, err = refused(root, "decide", "D-1", "approve", "--", "--run", "y",
                             "--json")
    assert "[origin/" not in (out + err), (out, err)


def test_examples():
    """By hand from O-RUN: the calls that are run commands and the calls that
    are not, decision through the dispatcher itself."""
    from vsdd.hooks import origin as ORIGIN
    from vsdd.rules import gate_guard as GG
    from vsdd.state import origin_refusal as RF

    def decision(argv: tuple[str, ...]) -> bool:
        args = _namespace(argv)
        if args is None:
            return False  # the command's own parse refuses: exit 2 at once
        command = _command(argv)
        call = GG.ToolCall(
            command.words, RF.given_flags(command, list(argv), args), "", False
        )
        return ORIGIN.is_run_command(call)

    yes = [("gate", "red", "--story", STORY, "--run", "r-1"), ("gate", "spec"),
           ("gate", "plan"), ("gate", "plan", "--story", STORY, "--run", "r-1"),
           ("idea", "register", "--idea-uri", "x")]
    no = [("gate", "spec", "--only", "prd"), ("gate", "plan", "--story", STORY),
          ("status", "--fix"), ("report", "debt")]
    for argv in yes:
        assert decision(argv), argv
    for argv in no:
        assert not decision(argv), argv
    # `survey` is the dispatcher's own early return: O-OPEN refuses it as a
    # precondition, so the answer lists every row and exits 1, not 2.


def _command(argv):
    from vsdd.cli import dispatch

    words = tuple(w for w in argv if not w.startswith("-"))
    table = dispatch.commands()
    for candidate in sorted(table, key=len, reverse=True):
        if words[:len(candidate)] == candidate:
            return table[candidate]
    return None


def _namespace(argv):
    """The first parse's namespace, or ``None`` when the command's own
    parser refuses these tokens — a usage error that exits 2 before
    ``run_gate`` runs, so the decision is moot."""
    from vsdd.cli import dispatch

    command = _command(argv)
    parser = dispatch._Parser(prog="x")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--wait")
    if command.configure is not None:
        command.configure(parser)
    try:
        return parser.parse_args(list(argv[len(command.words) :]))
    except dispatch.Refuse:
        return None


def test_differential():
    """A second decision, from O-RUN's sentences, agrees over every
    registered command and generated arguments."""
    from vsdd.cli import dispatch
    from vsdd.hooks import origin as ORIGIN
    from vsdd.rules import gate_guard as GG
    from vsdd.state import origin_refusal as RF

    callers = tomllib.loads(WALLS.read_text(encoding="utf-8"))["callers"]
    entries = [entry for rows in callers.values() for entry in rows]

    def second(words: tuple[str, ...], argv: tuple[str, ...]) -> bool:
        # The decision read from O-RUN's own sentences, on the raw tokens: a
        # token of value --run before the first lone --, or the words begin a
        # listed entry no longer callers entry outstrips.
        head: list[str] = []
        for token in argv:
            if token == "--":
                break
            head.append(token)
        if "--run" in head:
            return True
        matching = [entry.split() for entry in entries
                    if words[:len(entry.split())] == tuple(entry.split())]
        run_entries = [entry.split() for entry in ORIGIN.RUN_COMMANDS
                       if words[:len(entry.split())] == tuple(entry.split())]
        if not run_entries:
            return False
        own = max(len(entry) for entry in run_entries)
        longer = any(len(entry) > own for entry in matching)
        return not longer

    table = dispatch.commands()
    for words in sorted(table):
        for extra in ([], ["--run", "r-1"], ["--json"], ["--run", "r-1", "--json"],
                      ["--", "--run", "r-1"], ["--only", "prd", "--", "--run", "r-1"]):
            command = table[words]
            args = _namespace(tuple(words) + tuple(extra))
            if args is None:
                continue  # a usage error: the command's own parse exits 2 first
            flags = RF.given_flags(command, ["vsdd", *words, *extra], args)
            call = GG.ToolCall(words, flags, "", False)
            assert ORIGIN.is_run_command(call) == second(words, tuple(extra)), (
                words, extra)


def test_dest_tie():
    """Every flag of ``[callers]`` and ``--run`` lands in the dest of its
    spelling: the second parse reports the flag as the command spells it."""
    from vsdd.cli import dispatch
    from vsdd.state import origin_refusal as RF

    table = dispatch.commands()
    cases = {
        ("gate", "red"): (["--story", STORY, "--run", "r-1"],
                          ["--refreeze", "--story", STORY, "--run", "r-1"],
                          ["--story", STORY, "--run=r-9"]),
        ("gate", "spec"): (["--only", "prd"],),
        ("gate", "plan"): (["--story", STORY], ["--story", STORY, "--run", "r-1"]),
        ("status",): (["--fix"],),
    }
    for words, flagsets in cases.items():
        command = table[words]
        for flagset in flagsets:
            args = _namespace(tuple(words) + tuple(flagset))
            assert args is not None, (words, flagset)
            flags = RF.given_flags(command, ["vsdd", *words, *flagset], args)
            for flag in flagset:
                if flag.startswith("--"):
                    assert flag.split("=")[0] in flags, (words, flagset, flags)
            if "--run" in flagset:
                assert "--run" in flags, flags
                assert "--run_id" not in flags, flags


def test_light(tmp_path):
    """A fresh interpreter's ``vsdd status`` imports no module of
    ``vsdd.rules`` — the dispatcher's own gate pays nothing."""
    root = prepared(tmp_path)
    script = (
        "import sys; sys.path.insert(0, {py!r});"
        "from vsdd.cli import dispatch;"
        "code = dispatch.main(['status', '--json'],"
        "                     stdout=__import__('io').StringIO(),"
        "                     stderr=__import__('io').StringIO(),"
        "                     cwd={root!r},"
        "                     environ={{'HOME': {home!r}}},"
        "                     stdin_tty=True);"
        "print(sorted(m for m in sys.modules if m.startswith('vsdd.rules')))"
    ).format(py=str(PLUGIN_PY), root=str(root), home=str(root))
    proc = subprocess.run([sys.executable, "-B", "-c", script],
                          capture_output=True, text=True, timeout=300,
                          env={"HOME": str(root), "PATH": ""})
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "[]", proc.stdout


@pytest.mark.origin_refused
def test_worker(tmp_path):
    """U6: a gate that went detached — its worker is no command of the
    dispatcher and finishes unjudged; the clerk's detach is taken to the
    gate, the re-attach is served, and the call with no marker is refused
    and starts no job."""
    import ast

    p = rule_projects.story_project(tmp_path)
    # The worker's imports, read by ast: no module of vsdd.cli — its entry is
    # not the dispatcher's, so a detached job finishes unjudged.
    worker = PLUGIN_PY / "vsdd" / "gates" / "job_worker.py"
    tree = ast.parse(worker.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module)
    clerks = [name for name in imported
              if name == "vsdd.cli" or name.startswith("vsdd.cli.")]
    assert not clerks, sorted(imported)
    # The detach: --wait 0 answers the job's registration, not a refusal.
    key = write(p.root, session_id=story_ready.SESSION)
    code, out, err = refused(p.root, "gate", "red", "--story", STORY, "--run", p.run,
                             "--wait", "0", "--json", key=key)
    assert code != 2, (code, out, err)
    assert "[origin/" not in (out + err), (code, out, err)
    # The clerk's re-attach is served: a fresh marker, the gate's answer.
    key = write(p.root, session_id=story_ready.SESSION + "-again")
    code, out, err = refused(p.root, "gate", "red", "--story", STORY, "--run", p.run,
                             "--wait", "120", "--json", key=key)
    assert code in (0, 1), (code, out, err)
    assert "[origin/" not in (out + err), (code, out, err)
    # With no marker the re-attach is refused, and starts no job.
    jobs = p.root / ".factory" / "local" / "jobs"
    before = sorted(str(x.relative_to(p.root)) for x in jobs.rglob("*")) \
        if jobs.is_dir() else []
    code, out, err = refused(p.root, "gate", "red", "--story", STORY, "--run", p.run,
                             "--wait", "0", "--json")
    assert code == 2, (code, err)
    assert "[origin/unjudged]" in err, err
    after = sorted(str(x.relative_to(p.root)) for x in jobs.rglob("*")) \
        if jobs.is_dir() else []
    assert after == before


def test_run_record(tmp_path):
    """5.1: ``live_run`` answers both names empty for no run, an ended run,
    an unsafe id and a corrupt record, and never raises."""
    from vsdd.state import origin_refusal as RF
    from vsdd.state.runs import run_end, run_open

    root = prepared(tmp_path)
    assert RF.live_run(root, "no-such-run") == {"workflow": "", "subject": ""}
    assert RF.live_run(root, "") == {"workflow": "", "subject": ""}
    assert RF.live_run(root, "../x") == {"workflow": "", "subject": ""}
    record = run_open(root, workflow="story", cycle="", session="s", subject=STORY)
    run_id = record["id"]
    assert RF.live_run(root, run_id) == {"workflow": "story", "subject": STORY}
    run_end(root, run_id)
    assert RF.live_run(root, run_id) == {"workflow": "", "subject": ""}
    (root / ".factory" / "local" / "runs" / "corrupt" ).mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "local" / "runs" / "corrupt" / "record.json").write_text(
        "{not json", encoding="utf-8"
    )
    assert RF.live_run(root, "corrupt") == {"workflow": "", "subject": ""}


@pytest.mark.origin_refused
def test_log_fault(tmp_path):
    """5.1: no events directory and an unwritable one leave the refusal
    standing."""
    from vsdd.state import origin_refusal as RF

    root = prepared(tmp_path)
    fields = RF.event_fields("run", None, run="r", command="gate red")
    RF.log_refusal(root, "sess-log", fields)  # the project's own log home
    RF.log_refusal(root, "", fields)  # no session to name: nothing written
    unwritable = Path(tmp_path) / "blocked"
    unwritable.write_text("a file, not a directory", encoding="utf-8")
    RF.log_refusal(root, "sess-log", fields, )  # the default home still answers
    import os

    environ_backup = dict(os.environ)
    try:
        os.environ["VSDD_EVENTS_DIR"] = str(unwritable / "inner")
        RF.log_refusal(root, "sess-log", fields)  # the write fault is swallowed
    finally:
        os.environ.clear()
        os.environ.update(environ_backup)
    code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", "--json")
    assert code == 2 and "[origin/unjudged]" in err, (code, err)


@pytest.mark.origin_refused
def test_flags_fault(tmp_path):
    """A second parse that fails still refuses: every dest counts as given,
    and the decision is the refusal, never a crash."""
    from vsdd.cli import dispatch
    from vsdd.state import origin_refusal as RF

    root = prepared(tmp_path)
    command = dispatch.commands()[("gate", "red")]
    args = _namespace(("gate", "red", "--story", STORY, "--run", "r-1"))
    flags = RF.given_flags(command, ["vsdd", "gate", "red", "--no-such-option", "x"],
                           args)
    assert "--run" in flags and "--json" in flags, flags
    # A lone -- ends the options: what stands after it is a value, never an
    # option. The second parse of gate red's tokens then fails on the
    # leftover — gate red takes no positional — and a parse that fails counts
    # every dest as given (plan 3.3): the flags are all of them, the hidden
    # option among them only by that rule and never as a typed option.
    hidden = RF.given_flags(
        command,
        ["vsdd", "gate", "red", "--story", STORY, "--run", "r-1", "--", "--refreeze"],
        args,
    )
    assert set(hidden) == {f"--{dest}" for dest in vars(args)}, hidden
    code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", "--json")
    assert code == 2, (code, err)
    assert "[origin/unjudged]" in err, err


def test_raw_command_flags():
    """3.3's raw command: its flags are its tokens before the lone ``--``;
    what stands behind it is the command's payload, never an option (D3)."""
    import argparse

    from vsdd.cli import dispatch
    from vsdd.state import origin_refusal as RF

    def configure(parser):
        parser.add_argument("--run")

    command = dispatch.Command(words=("fakework", "raw"), summary="stand-in",
                               run=None, configure=configure, raw=True)
    # --run travels before the lone -- and is read; the --run behind it is
    # the payload, and the second parse never sees it.
    args = argparse.Namespace(tokens=["--run", "r-1", "--", "--run", "y"],
                              json=True, wait=None)
    flags = RF.given_flags(command, ["vsdd", "fakework", "raw"], args)
    assert flags == ("--run",), flags
    # No lone --: every token is a flag carrier.
    args = argparse.Namespace(tokens=["--run", "r-1"], json=True, wait=None)
    flags = RF.given_flags(command, ["vsdd", "fakework", "raw"], args)
    assert flags == ("--run",), flags
    # No flags before the --: the payload alone, none given.
    args = argparse.Namespace(tokens=["--", "--run", "y"], json=True, wait=None)
    flags = RF.given_flags(command, ["vsdd", "fakework", "raw"], args)
    assert flags == (), flags
    # A token before the lone -- that the second parse refuses: the parse
    # fails, and every dest of the second parser counts as given (3.3). The
    # namespace is the dispatcher's raw one: the tokens and nothing else.
    args = argparse.Namespace(tokens=["--bogus", "--", "--run", "y"])
    flags = RF.given_flags(command, ["vsdd", "fakework", "raw"], args)
    assert flags == ("--json", "--wait", "--run"), flags


@pytest.mark.origin_refused
def test_remedy_start(tmp_path):
    """The start line is the remedy: a real launch by name through the real
    recorder, then the refused command from a step of that run — the hook
    serves the step the key, and the same command is admitted."""
    from tests.hooks import origin_steps
    from tests.hooks.runner_helpers import run_hook
    from tests.hooks.test_runner import base_env, bash_call

    p = rule_projects.story_project(tmp_path)
    session_keys = origin_steps.session(
        tmp_path, p.root, shipped=True, keys=("name",),
        session_id="sess-remedy", agent_id="agent-9", run=p.run,
    )
    assert session_keys["transcript_path"]
    # The refused call: the message's start line names the command and the
    # subject (D7).
    key = write(p.root, session_id="sess-remedy-refused",
                origin=verdict("not_shipped", keys=[]))
    code, out, err = refused(p.root, "gate", "red", "--story", STORY, "--run", p.run, "--json",
                             key=key)
    assert code == 2, err
    message = err.strip()
    assert "Start it by its command: /vsdd-factory:story" in message, message
    assert f"/vsdd-factory:story {STORY}" in message, message
    # The remedy, run as the refused caller runs it: the same command from a
    # step of the shipped run, through the real hook — the registry's own
    # rows judge the step and the runner rewrites the call with the key.
    payload = bash_call(p.root, f"vsdd gate red --story {STORY} --run {p.run} --json")
    payload["agent_type"] = "vsdd-factory:clerk"
    payload.update(session_keys)
    hooked, out, err = run_hook(payload, "gate", env=base_env(p.root))
    assert hooked == 0, (out, err)
    rendered = json.loads(out)["hookSpecificOutput"]["updatedInput"]["command"]
    assert rendered.startswith("VSDD_CALLER="), rendered
    served_key = rendered.split(" ")[0][len("VSDD_CALLER="):]
    code, out, err = refused(p.root, "gate", "red", "--story", STORY, "--run", p.run,
                             "--wait", "180", "--json", key=served_key)
    assert code != 2, (code, out, err)
    assert "[origin/" not in (out + err), (code, out, err)


@pytest.mark.origin_refused
def test_remedy_alone(tmp_path):
    """``cd x && vsdd gate red ...`` refused; the command alone admitted."""
    root = prepared(tmp_path)
    (root / "x").mkdir(exist_ok=True)
    proc = subprocess.run(
        ["/bin/sh", "-c",
         f"cd x && '{PLUGIN_PY.parent / 'bin' / 'vsdd'}' gate red --story {STORY} --run r-1"],
        capture_output=True, text=True,
        env={"HOME": str(Path(root).parent), "PATH": os.environ.get("PATH", "")},
        cwd=str(root), timeout=300,
    )
    assert proc.returncode == 2 and "[origin/" in proc.stderr
    key = write(root, session_id=story_ready.SESSION)
    code, out, err = refused(root, "gate", "red", "--story", STORY, "--run", "r-1", key=key)
    assert "[origin/" not in (out + err), (code, out, err)


def test_remedy_tools(tmp_path):
    """``vsdd status`` gives the next command and ``vsdd doctor`` runs its
    origin checks: the tools of the blind start line work."""
    root = prepared(tmp_path)
    code, out, err = refused(root, "status", "--json")
    assert code == 0, err
    data = json.loads(out)
    assert data.get("next", {}).get("command", "") or data.get("ok"), data
    code, out, err = refused(root, "doctor", "--json")
    assert "[origin/" not in (out + err), (code, out, err)


def test_selftest_step_results_case_blocks_as_expected(tmp_path):
    """The registry's own step-results selftest case blocks as its code says
    under the ``hooks selftest`` machinery: the case's probe carries no
    verdict, so the rule's own O-STORE refusal (not_shipped_run) is the
    block, and ``vsdd hooks selftest`` confirms the gate (the cross readings
    test_session_rules__gate_guard and test_hook_core__rules_order both
    stand on it)."""
    from tests.hooks.test_runner import base_env
    from tests.tool_path import interpreter_env, with_uv
    from vsdd.cli import cmd_hooks
    from vsdd.hooks import registry
    from vsdd.hooks.caller import PLUGIN_ROOT

    entries = [entry for entry in registry.RULES if entry.id == "step-results"]
    assert entries, "the shipped registry lost the step-results rule"
    # the launcher's children find uv and its interpreters on any machine: a
    # hosted runner keeps uv on the PATH alone (setup-uv's own folder, which
    # no of the launcher's fallback folders names) and the interpreters where
    # only UV_PYTHON_INSTALL_DIR names them (tests/tool_path.py; the
    # selftest's own test builds the same environment, see selftest_env in
    # tests/hooks/test_hook_core_prompt.py)
    environment = dict(base_env(PLUGIN_ROOT))
    environment["PATH"] = with_uv()
    environment.update(interpreter_env())
    # a home of the test's own: the launcher's fallback folders under the
    # person's home (~/.local/bin, ~/.cargo/bin) then hold no uv on any
    # machine, so the PATH above is what the case stands on here as it is on
    # a hosted runner
    environment["HOME"] = str(tmp_path / "home")
    (tmp_path / "home").mkdir()
    environment["XDG_CACHE_HOME"] = str(tmp_path / ".cache")
    result, code = cmd_hooks.selftest(PLUGIN_ROOT, environment, rules=entries)
    statuses = [(case["rule"], case["code"], case["status"])
                for case in result["cases"]]
    assert statuses == [("step-results", "not_shipped_run", "blocked")], statuses
    assert code == 0, statuses


def test_the_selftest_page_names_the_runner_cases():
    """WR-origin-refusals-C2-2: the selftest page's three runner cases are
    the registry's own table, in its order — the store door's refusal
    spelled as the registry spells it, and no other pair beside."""
    import re

    from tests.design import design_path
    from vsdd.hooks import registry

    page = " ".join(design_path("commands/hooks-selftest.md").read_text(encoding="utf-8").split())
    found = re.search(
        r"`SELFTEST` table, which holds the fenced slice rules' three \(([^)]*)\)", page
    )
    assert found, page
    pairs = re.findall(r"`([a-z-]+)`/`([a-z_]+)`", found.group(1))
    assert pairs == [(case.rule, case.code) for case in registry.SELFTEST], pairs
