"""The command tests (plan 7, ``cm``): every flag, every refusal, the
exits, the resume after a stop, a terminal-first script, and -- through the
stand-in world ``W`` -- a typed answer the real ``decisions`` rule settles.

The environment: the stand-in is ``--claude``; ``--claude-home`` is a
temporary directory of the test; the children run with ``-B``; no test
starts a real ``claude`` session.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.e2e.proofs import record as RC
from tests.e2e.proofs import run as run_module

# widen-proof-drivers-r2-C2-2: the PATH stand-ins around every test here
from tests.unit import proof_drivers_world
from tests.unit.proof_drivers_world import (claude_stand_ins_on_path,  # noqa: F401
                                            write_logging_stand_ins,
                                            write_wrapper)

CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]

SCRIPT = """proof = "tiny"
recipe = "empty"
max_turns = 12

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[answers]
brief = "approve"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "start the project"
  caps = "w"
"""

START_ENTRY = {
    "match": "start the project",
    "acts": [{"init": ["--fresh"]},
             {"open": {"kind": "brief", "cycle": "c-1", "packet": "# Brief",
                      "settle": False}}],
    "result": {"subtype": "success", "is_error": False, "num_turns": 2,
               "total_cost_usd": 0.4},
}
DECIDE_ENTRY = {
    "match": "/vsdd-factory:decide",
    "acts": [{"expand": {}}],  # the act plays the prompt the driver typed
    "result": {"subtype": "success", "is_error": False, "num_turns": 1,
               "total_cost_usd": 0.02},
}

#: A script whose goal never holds: the run stops ``needs_person`` after the
#: two sessions the entries above play.
STOP_SCRIPT = """
proof = "stop"
recipe = "empty"
max_turns = 12

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[answers]
brief = "approve"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "start the project"
  caps = "w"
"""


def _world_file(tmp_path: Path, entries: list) -> Path:
    world = tmp_path / "world.json"
    world.write_text(json.dumps({"entries": entries, "taken": []}), encoding="utf-8")
    return world


def _wrapper(tmp_path: Path) -> Path:
    from tests.unit.proof_drivers_world import write_wrapper

    return write_wrapper(tmp_path)


def _refusing_path(tmp_path: Path) -> tuple[Path, tuple[Path, Path]]:
    """A PATH-prepended folder whose stand-ins record every call they are
    asked for and refuse (WR-C1-1, part 4: the tests of the refusal can
    never reach a real program, also when their own break row drops it).
    Two names, ``claude`` and ``claude-code`` (widen-proof-drivers-r2-C2-1:
    a drifted default spells the second, and the PATH would answer it).
    Returns the folder and the two logs the stand-ins append to. The
    log's path stands quoted in the script (co-final-product-160-C2-1):
    a folder whose name holds a blank gathers its own calls."""
    import shlex

    folder = tmp_path / "refusing-path"
    folder.mkdir(exist_ok=True)
    logs: list[Path] = []
    for name in ("claude", "claude-code"):
        log = tmp_path / f"refusing-path-{name}.log"
        binary = folder / name
        binary.write_text(
            "#!/bin/sh\n"
            f"printf '%s\\n' \"$*\" >> {shlex.quote(str(log))}\n"
            "echo 'stand-in: refusing to start claude'\n"
            "exit 1\n",
            encoding="utf-8",
        )
        binary.chmod(0o755)
        logs.append(log)
    return folder, (logs[0], logs[1])


def _log_lines(log: Path) -> list[str]:
    """The calls the refusing stand-in recorded: none, when the refusal
    stood."""
    if not log.is_file():
        return []
    return [line for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _run(next_dir: Path, argv: list[str], env: dict) -> subprocess.CompletedProcess:
    environment = dict(os.environ)
    environment.update(env)
    return subprocess.run(CMD + argv, cwd=next_dir, capture_output=True, text=True,
                          env=environment, timeout=600)


def _call_problems(source: str, filename: str) -> list[str]:
    """The calls of the command in one file's source that name no
    ``--claude``/``--claude-home`` pair: the reading guard's scan, a
    module-level function of the source text so a synthetic source is
    scored too (widen-proof-drivers-r2-C2-2). The shapes are read equally:
    the calls that start a child beside the wrapper -- the spellings
    that hand an environment over (``os.execve``, ``os.execvpe``,
    ``os.execle``, ``os.execlpe``, an ``os.spawn*e`` spelling,
    ``os.posix_spawn``, ``os.posix_spawnp``) and the spellings whose
    child takes the process's own (the bare ``os.spawn*`` spellings,
    ``os.system``, ``os.popen``, ``pty.spawn``) -- each flagged wherever
    it stands. No layer of the fixture reads the environment such a call
    hands over, ``os.popen`` excepted: it starts a ``subprocess.Popen``
    with no ``env=``, which the judge reads as the process's own
    environment, and the ``PATH`` its shell line sets is read by no layer
    (ORCH-1123),
    the calls by name (``_run``, ``_parse``, ``run_module.main``), a
    ``CMD + [...]`` join, a ``sh -c`` resume line, and -- carried by
    shape, not by the name it is typed through -- any use of the ``CMD``
    name or of the runner script's own path, outside the ``_run`` helper
    whose callers are read as ``_run`` calls."""
    import ast
    # the one rule beside the base's scan (ORCH-1123's ruling; its words
    # brought level and its names widened in the close-out, ORCH-1297):
    # the calls that start a child the Popen wrapper does not read -- the
    # spellings that hand an environment over, and the spellings whose
    # child takes the process's own at exec time. Measured: no file of
    # the eight spells one of the new names.
    handed_without_subprocess = {"execve", "execvpe", "execle", "execlpe",
                                 "posix_spawn", "posix_spawnp"} | {
        "spawnv", "spawnve", "spawnvp", "spawnvpe",
        "spawnl", "spawnle", "spawnlp", "spawnlpe",
        "system", "popen",
    }
    own_environment_child = {"spawnv", "spawnvp", "spawnl", "spawnlp",
                             "system", "popen"}


    tree = ast.parse(source)
    found: dict[int, str] = {}

    def _note(node: ast.Call, message: str) -> None:
        """One problem per line the call stands in: a call nested in
        another (``list(CMD)`` in a join) is judged with its carrier."""
        found.setdefault(node.lineno, message)

    def _spoken(node: ast.expr) -> set[str]:
        """The string literals of one argument, its literal list and tuple
        members and joins included; calls (``str(...)``) are not entered."""
        found: set[str] = set()
        for inner in ast.walk(node):
            if isinstance(inner, ast.Call):
                continue
            if isinstance(inner, ast.Constant) and isinstance(inner.value, str):
                found.add(inner.value)
        return found

    def _function_of(owners: dict, node: ast.AST):
        return owners.get(id(node))

    def _cmd_literal(node: ast.expr):
        """The constants a ``CMD + [...]`` argument spells, or None for any
        other shape -- ``CMD + argv`` in a helper spells none and is not
        read here: the helper's callers are checked as ``_run`` calls."""
        if not (isinstance(node, ast.BinOp) and isinstance(node.left, ast.Name)
                and node.left.id == "CMD"):
            return None
        spoken = _spoken(node.right)
        return spoken or None

    def _resume_holder(node: ast.Call):
        """The variable a ``["sh", "-c", NAME]`` call reads, or None."""
        first = node.args[0] if node.args else None
        if not (isinstance(first, ast.List) and len(first.elts) == 3):
            return None
        sh, dash, given = first.elts
        if (isinstance(sh, ast.Constant) and sh.value == "sh"
                and isinstance(dash, ast.Constant) and dash.value == "-c"
                and isinstance(given, ast.Name)):
            return given.id
        return None

    def _resume_lines(function, holder: str) -> list[str]:
        """The constant parts of every f-string the function's assignments
        join into ``holder``."""
        found: list[str] = []
        for stmt in ast.walk(function):
            if (isinstance(stmt, ast.Assign)
                    and isinstance(stmt.value, ast.JoinedStr)
                    and any(isinstance(target, ast.Name) and target.id == holder
                            for target in stmt.targets)):
                found.append("".join(
                    piece.value for piece in ast.walk(stmt.value)
                    if isinstance(piece, ast.Constant)
                    and isinstance(piece.value, str)))
        return found

    def _of_the_helper(owners: dict, node: ast.AST) -> bool:
        """True for a call inside a file's ``_run`` helper: the helper
        builds the command its callers are judged on and spells none of
        the flags itself (widen-proof-drivers-r2-C2-2)."""
        owner = _function_of(owners, node)
        return owner is not None and owner.name == "_run"

    def _carries_the_command(node: ast.Call) -> bool:
        """widen-proof-drivers-r2-C2-2: the command recognised by shape,
        not by the name it is typed through -- a ``CMD`` name anywhere
        among the call's arguments (a join either side, a starred splat,
        a bare name, a wrapping ``list()``), or the runner script's own
        path among the constants."""
        for arg in (*node.args, *(keyword.value for keyword in node.keywords)):
            for inner in ast.walk(arg):
                if (isinstance(inner, ast.Name)
                        and inner.id == "CMD"):
                    return True
                if (isinstance(inner, ast.Constant)
                        and inner.value == "tests/e2e/proofs/run.py"):
                    return True
        return False

    owners: dict[int, ast.FunctionDef] = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for inner in ast.walk(node):
                owners[id(inner)] = node
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        # the os rule is judged for every call that starts a child the
        # wrapper does not read, wherever the call stands (ORCH-1123,
        # part 3; the names widened and the words leveled in the
        # close-out, ORCH-1297)
        if (isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and ((node.func.value.id == "os"
                      and node.func.attr in handed_without_subprocess)
                     or (node.func.value.id == "pty"
                         and node.func.attr == "spawn"))):
            if node.func.value.id == "os" and node.func.attr == "popen":
                # co-final-product-406-C1-2: os.popen starts a real
                # subprocess.Popen with no env=, and the judge reads it
                # as the process's own environment -- its message says so
                _note(node, "os.popen() starts a subprocess.Popen with "
                            "no env=, which the judge reads as the "
                            "process's own environment; the PATH its "
                            "shell line sets is read by no layer")
            elif (node.func.attr in own_environment_child
                    or node.func.value.id == "pty"):
                _note(node, f"{node.func.value.id}.{node.func.attr}() "
                            "hands a child the process's own environment, "
                            "read by no layer at the call")
            else:
                _note(node, f"{node.func.value.id}.{node.func.attr}() "
                            "hands a child an environment the fixture "
                            "does not read")
        name = node.func.attr if isinstance(node.func, ast.Attribute) \
            else getattr(node.func, "id", "")
        words: set[str] = set()
        for arg in (*node.args, *(k.value for k in node.keywords)):
            words |= _spoken(arg)
        command_call = name in ("_run", "_parse") or (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "run_module"
            and name == "main")
        if command_call:
            if "--claude" not in words or "--claude-home" not in words:
                owner = _function_of(owners, node)
                body = ast.dump(owner) if owner is not None else ""
                refusal_test = "default claude is not played" in body
                if not refusal_test:
                    _note(node, f"{name}() names no "
                                "--claude/--claude-home pair")
        elif (pair := _cmd_literal(node.args[0] if node.args else None)) is not None:
            # a subprocess.run(CMD + [...]) call: the flags must stand in
            # the command the call spells
            if "--claude" not in pair or "--claude-home" not in pair:
                _note(node, f"{name}(CMD + ...) names no "
                            "--claude/--claude-home pair")
        elif (holder := _resume_holder(node)) is not None:
            # a sh -c resume line: the line the variable joins spells
            # both flags, as the command's own resume line rides them
            owner = _function_of(owners, node)
            lines = _resume_lines(owner, holder) if owner is not None else []
            if not any("--claude " in one and "--claude-home " in one
                       for one in lines):
                _note(node, f"{name}(sh -c {holder}) spells no resume line "
                            "with --claude/--claude-home")
        elif (not _of_the_helper(owners, node)
              and _carries_the_command(node)):
            # widen-proof-drivers-r2-C2-2: a call that carries the
            # command by shape spells both flags however it is built
            if "--claude" not in words or "--claude-home" not in words:
                _note(node, f"{name}() carries the command and names no "
                            "--claude/--claude-home pair")
        elif name == "Driver" and "claude_bin" not in \
                {keyword.arg for keyword in node.keywords}:
            owner = _function_of(owners, node)
            body = ast.dump(owner) if owner is not None else ""
            if "Recorder" not in body and "run_attempt" not in body:
                _note(node, "Driver() names no claude_bin, its test "
                            "replaces no acts")
    return [f"{filename}:{lineno} {message}" for lineno, message in found.items()]


@pytest.fixture()
def next_tree():
    """The next/ root the tests run in: the working directory of ``C``."""
    return Path(run_module.NEXT)


def test_the_first_flow_typing_a_real_decision(tmp_path, next_tree):
    """``dr::decide_real`` through ``C`` and ``W``: the typed answer settles
    an open ``brief`` by the real ``decisions`` rule; the reply's
    ``command.json`` holds ``--resume <id>`` (D2)."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    turns = [turn for turn in record["turns"] if turn["attempt"] is not None]
    assert len(turns) >= 2, done.stdout + done.stderr
    reply = turns[1]
    assert reply["row"] == "decide" and reply["act"] == "reply"
    assert reply["decision"] == {"id": "brief", "kind": "brief", "choice": "approve"}
    assert reply["into"] == turns[0]["session_id"] and turns[0]["session_id"]
    command = json.loads((run_dir / "attempt-2" / "command.json").read_text())
    assert "--resume" in command["argv"]
    assert command["argv"][command["argv"].index("--resume") + 1] == turns[0]["session_id"]
    # the real rule settled it: the project's decision record answers approve
    from vsdd.state.decisions import decision_read

    settled = decision_read(run_dir / "project", "brief")
    assert settled is not None and settled["status"] == "approved"
    assert settled["choice"] == "approve"


def test_the_expand_refusal_is_the_turns_answer(tmp_path, next_tree):
    """An answer the rule refuses: the expansion's refusal rides the result,
    the world does not move, and 5.2's row 4 answers ``needs_person`` with
    the ``--say`` remedy in the resume line (WR-C1-4) -- never the bare
    ``session`` stop."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    bad = dict(DECIDE_ENTRY)
    bad["acts"] = [{"expand": {"args": "brief approve digest=stale"}}]
    world = _world_file(tmp_path, [START_ENTRY, bad])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "needs_person", (
        done.stdout + done.stderr + json.dumps(record["stop"]))
    assert "digest" in record["stop"]["detail"] or "refused" in record["stop"]["detail"]
    resume = record["stop"]["resume"]
    assert "--say" in resume and "/vsdd-factory:decide brief approve" in resume, resume
    expansion = [turn for turn in record["turns"] if turn["attempt"] is not None][-1]
    assert expansion["act"] == "reply"


def test_list_prints_the_shipped_scripts(tmp_path, next_tree):
    """WR-C1-1: every call of the driver names the stand-in and a scratch
    home -- the pure ``--list`` call included."""
    wrapper = _wrapper(tmp_path)
    home = tmp_path / "list-home"
    home.mkdir()
    done = _run(next_tree, ["--list", "--claude", str(wrapper),
                            "--claude-home", str(home)], {})
    names = done.stdout.split()
    assert "green" in names and "brown-ingest" in names and "brown-bare" in names
    assert done.returncode == 0


def test_flags_of_the_command(tmp_path, next_tree):
    """``cm::flags``: each flag parses; an option a script names is raised
    on the command line without editing a script (the launch, item 5); and
    every refusal runs the remedy it prints (WR-9 part 4)."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    # an unknown proof; the remedy -- a script's path -- gets past it
    refused = _run(next_tree, ["nowhere", "--dir", str(tmp_path / "x"), "--claude",
                               str(wrapper), "--claude-home", str(home)], {})
    assert refused.returncode == 2 and "unknown proof" in refused.stderr
    remedy = _run(next_tree, [str(script), "--dir", str(tmp_path / "xr"),
                              "--claude", str(tmp_path / "no-such-bin"),
                              "--claude-home", str(home)], {})
    assert "unknown proof" not in remedy.stderr, remedy.stderr
    # a script whose condition is outside 3.3 (its stem still proof's own);
    # the remedy -- the bare-command spelling -- gets past it
    baddir = tmp_path / "scripts"
    baddir.mkdir()
    bad = baddir / "tiny.toml"
    bad.write_text(SCRIPT.replace('goal = ["next=done"]',
                                  'goal = ["next=workflow:/x:y"]'), encoding="utf-8")
    refused = _run(next_tree, [str(bad), "--dir", str(tmp_path / "y"), "--claude",
                               str(wrapper), "--claude-home", str(home)], {})
    assert refused.returncode == 2
    assert "status prints the bare name" in refused.stderr
    # the remedy, typed as the refusal prints it: the goal spelled
    # next=workflow:wave, edited into the same script -- it gets past the
    # refusal (WR-9 part 4); the play moves on to the next refusal, which
    # the silent no-such-binary answers
    bad.write_text(bad.read_text(encoding="utf-8").replace(
        'next=workflow:/x:y', 'next=workflow:wave'), encoding="utf-8")
    remedy = _run(next_tree, [str(bad), "--dir", str(tmp_path / "yr"), "--claude",
                              str(tmp_path / "no-such-bin"),
                              "--claude-home", str(home)], {})
    assert "status prints the bare name" not in remedy.stderr, remedy.stderr
    assert "claude is missing" in remedy.stderr, remedy.stderr
    # claude missing; the remedy -- pass --claude <binary> -- gets past it:
    # the stand-in answers for claude and the play moves on
    refused = _run(next_tree, [str(script), "--dir", str(tmp_path / "z"),
                               "--claude", str(tmp_path / "no-such-bin"),
                               "--claude-home", str(home)], {})
    assert refused.returncode == 2 and "claude is missing" in refused.stderr
    remedy = _run(next_tree, [str(script), "--dir", str(tmp_path / "zr"),
                              "--claude", str(wrapper), "--claude-home", str(home)], {})
    assert "claude is missing" not in remedy.stderr, remedy.stderr
    assert (tmp_path / "zr" / "proof.json").is_file()
    # a --dir that holds another proof
    other = tmp_path / "other"
    other.mkdir()
    (other / "proof.json").write_text(json.dumps({"proof": "another"}), encoding="utf-8")
    refused = _run(next_tree, [str(script), "--dir", str(other),
                               "--claude", str(wrapper), "--claude-home", str(home)], {})
    assert refused.returncode == 2 and "another" in refused.stderr
    # another tier than the run's; the remedy -- play without --tier -- is
    # typed and gets past the tier refusal
    stored = other / "run.json"
    stored.write_text(json.dumps({"proof": "another", "tier": "roster"}), encoding="utf-8")
    refused = _run(next_tree, [str(script), "--dir", str(other), "--tier", "cheap",
                               "--claude", str(wrapper), "--claude-home", str(home)], {})
    assert refused.returncode == 2 and "tier" in refused.stderr
    remedy = _run(next_tree, [str(script), "--dir", str(other), "--claude",
                              str(wrapper), "--claude-home", str(home),
                              "--claude", str(tmp_path / "no-such-bin")], {})
    assert "another tier starts a new run" not in remedy.stderr, remedy.stderr
    # a cap raised on the command line, without editing the script: the
    # session's --max-budget-usd carries the raised dollars (the launch,
    # item 5; the minutes ride the driver's own limit)
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    _run(next_tree, [str(script), "--dir", str(tmp_path / "raised"),
                     "--claude", str(wrapper), "--claude-home", str(home),
                     "--raise", "w=9,7"],
         {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
          "PYTHONDONTWRITEBYTECODE": "1"})
    command = json.loads((tmp_path / "raised" / "attempt-1" /
                          "command.json").read_text())
    budget = command["argv"][command["argv"].index("--max-budget-usd") + 1]
    assert float(budget) == 9.0
    # an unknown caps name is refused loudly, naming the script's caps; the
    # remedy -- raise a caps name the script holds -- gets past it
    refused = _run(next_tree, [str(script), "--dir", str(tmp_path / "rr"),
                               "--claude", str(wrapper), "--claude-home", str(home),
                               "--raise", "nope=1"], {})
    assert refused.returncode == 2 and "no caps" in refused.stderr
    remedy = _run(next_tree, [str(script), "--dir", str(tmp_path / "rrr"),
                              "--claude", str(wrapper), "--claude-home", str(home),
                              "--raise", "w=1",
                              "--claude", str(tmp_path / "no-such-bin")], {})
    assert "no caps" not in remedy.stderr, remedy.stderr


def test_cm_paths_the_plugin_copy_precedes_the_first_act(tmp_path, next_tree):
    """``cm::paths`` (WG6-duties-9): before the first act the command writes
    ``run.json`` and copies the plugin, so a ``terminal`` row's command and
    a later session's ``path_entry`` name that copy."""
    script = tmp_path / "term.toml"
    script.write_text("""
proof = "term"
recipe = "empty"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["condition=none"]
caps = "w"

  [[phase.open]]
  id = "doctor"
  act = "terminal"
  text = "vsdd --help"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)], env)
    assert (run_dir / "proof.json").is_file(), done.stdout + done.stderr
    record = RC.read(run_dir)
    assert (run_dir / "plugin" / "bin" / "vsdd").is_file()
    stored = json.loads((run_dir / "run.json").read_text())
    assert stored["tier"] == "cheap" and stored["claude_version"]
    term = record["turns"][0]
    assert term["act"] == "terminal" and term["attempt"] is None
    assert term["exit_code"] == 0


def test_cm_resume_after_a_stop(tmp_path, next_tree):
    """Again after a stop: the next command on the same ``--dir`` recovers
    the attempt the record lacks, and refuses while the last pid lives."""
    script = tmp_path / "stop.toml"
    script.write_text("""
proof = "stop"
recipe = "empty"
max_turns = 12

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[answers]
brief = "approve"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "start the project"
  caps = "w"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    assert record["state"] == "stopped"
    # a recovered turn for an attempt the record lacks: forget one turn and
    # play again -- the project stands, the build is not run twice
    weakened = {**record, "turns": record["turns"][:-1]}
    (run_dir / "proof.json").write_text(json.dumps(weakened), encoding="utf-8")
    world.write_text(json.dumps({"entries": [START_ENTRY, DECIDE_ENTRY],
                                 "taken": []}), encoding="utf-8")
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    recovered = RC.read(run_dir)
    backs = [turn for turn in recovered["turns"] if turn["row"] == "recovered"]
    assert len(backs) == 1, "exactly the turn the record lacked is recovered"
    assert recovered["state"] in ("stopped", "done")
    # the last session alive, read in numeric order (WR-5 part 7): the
    # newest attempt is attempt-10, not attempt-9 read as a string; a dead
    # pid sits in attempt-9's file, the live one (this test's process) in
    # attempt-10's
    dead = subprocess.Popen(["sh", "-c", "exit 0"], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)
    dead.wait()
    (run_dir / "attempt-9").mkdir(parents=True, exist_ok=True)
    (run_dir / "attempt-9" / "pid").write_text(str(dead.pid), encoding="utf-8")
    (run_dir / "attempt-10").mkdir(parents=True, exist_ok=True)
    (run_dir / "attempt-10" / "pid").write_text(str(os.getpid()), encoding="utf-8")
    (run_dir / "proof.json").unlink()
    refused = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                               str(wrapper), "--claude-home", str(home)], env)
    assert refused.returncode == 2, refused.stdout + refused.stderr
    assert "alive" in refused.stderr
    # the remedy, typed as the refusal prints it: play the proof in a new
    # --dir -- the live pid of this test's process no longer bites (WR-9
    # part 4); the fresh play moves on to the world's next entries
    world.write_text(json.dumps({"entries": [START_ENTRY, DECIDE_ENTRY],
                                 "taken": []}), encoding="utf-8")
    remedy = _run(next_tree, [str(script), "--dir", str(tmp_path / "live"),
                              "--claude", str(wrapper), "--claude-home", str(home)],
                  env)
    assert "alive" not in remedy.stderr, remedy.stderr
    assert (tmp_path / "live" / "proof.json").is_file()


def test_cm_exit_paths(tmp_path, next_tree):
    """``dr::origin`` and ``cm::exit`` on the record: ``passed`` exits 0,
    a failed verdict stops ``origin``, nothing launched is exit 1."""
    # an improvised launch: the verdict fails, the driver stops `origin`
    script = tmp_path / "orig.toml"
    script.write_text("""
proof = "orig"
recipe = "empty"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "begin"
  caps = "w"
""", encoding="utf-8")
    run_dir = tmp_path / "run"
    attempts = [{"n": 1, "session_id": "s-1", "exit_code": 0, "killed": False,
                 "seconds": 1.0, "cost_usd": 0.1, "agent_starts": 0,
                 "origin": {"state": "failed", "reason": "not_held", "records": [],
                            "text": "an improvised launch"}}]
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({"attempts": attempts}),
                                      encoding="utf-8")
    # the record's exit rule, judged from the parts the command assembles
    origin = RC.origin_of([])
    checks = RC.checks_of(run_dir, [], fix_red=False)
    assert RC.ok_of(origin, checks) is False
    # the real function of the tie answers failed -> not ok
    real = RC.origin_check_result(run_dir)
    assert real.ok is False and real.counted is True


def test_cm_bare_check_runs_on_brown_bare(tmp_path):
    """``cm::bare_check``: the brown-bare run's checks hold the JUnit check
    beside ``origin_driver``, and no other script's run carries it."""
    from tests.e2e.proofs import record as rc

    for proof, counted in (("brown-bare", True), ("brown-ingest", False)):
        run_dir = tmp_path / proof
        run_dir.mkdir()
        (run_dir / "run.json").write_text(json.dumps({"attempts": []}), encoding="utf-8")
        checks = rc.checks_of(run_dir, [], fix_red=(proof == "brown-bare"))
        names = [check["name"] for check in checks]
        assert ("fix_red_reads_junit" in names) is counted, names


# --------------------------------------------------------------------------
# The exit codes of 3.1 (WR-9: one test per row of the table), the commit
# row (WR-1), the watch's pull (WR-2), --say (WR-7), --assert-only (WR-8),
# the resume line (WR-12) and the driver state a resume restores (WR-5).
# Measured beside these: after ``vsdd init --fresh`` on the ``empty`` recipe
# ``vsdd status`` answers ``condition = ready`` and ``next = workflow
# ingest``.

EXIT_SCRIPT = """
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

SHIP_ENTRY = {
    "match": "begin the shipped launch",
    "acts": [{"init": ["--fresh"]}, {"world": {"plugin_script": True}}],
    "result": {"subtype": "success", "is_error": False, "num_turns": 1,
               "total_cost_usd": 0.1, "session_id": "s-ship"},
}


def test_cm_exit_zero_when_done_and_passed(tmp_path, next_tree):
    """``cm::exit``: the last goal held with ``origin.state`` ``passed`` -- a
    shipped launch whose run record holds the manifest's digest -- exits 0."""
    script = tmp_path / "exit.toml"
    script.write_text(EXIT_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [SHIP_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["state"] == "done", done.stdout + done.stderr
    assert record["origin"]["state"] == "passed", record["origin"]
    assert done.returncode == 0, done.stdout + done.stderr
    # WR-11: the build's snapshot is 0, the snapshot after turn n is n.
    assert (run_dir / "snapshots" / "0.json").is_file()
    session_turns = [turn for turn in record["turns"] if turn["attempt"] is not None]
    assert session_turns[0]["snapshot"] == 1
    assert record["snapshots"] == len(record["turns"]) + 1


def test_cm_exit_one_when_next_is_human(tmp_path, next_tree):
    """A stop ``needs_person`` exits 1, and the record is written."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    assert RC.read(run_dir)["stop"]["reason"] in ("needs_person", "session")
    assert done.returncode == 1


def test_cm_exit_one_when_nothing_launched(tmp_path, next_tree):
    """A session asked for no workflow reads ``not_applicable``: the exit is
    1 although the last goal held (3.1's row)."""
    script = tmp_path / "exit.toml"
    script.write_text(EXIT_SCRIPT.replace('  workflow = "story"\n', ""),
                      encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [{
        "match": "begin the shipped launch",
        "acts": [{"init": ["--fresh"]}],  # no world act: no launch at all
        "result": {"subtype": "success", "is_error": False, "num_turns": 1,
                   "total_cost_usd": 0.1}}])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["origin"]["state"] == "not_applicable", record["origin"]
    assert done.returncode == 1


def test_cm_exit_130_records_the_interrupted_turn(tmp_path, next_tree, monkeypatch):
    """``cm::exit`` row: interrupted -- exit 130, the record written, and
    the turn of the session that was running when the signal landed (WR-24)."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    assert record["state"] == "stopped"
    weakened = {**record, "turns": record["turns"][:-1]}
    (run_dir / "proof.json").write_text(json.dumps(weakened), encoding="utf-8")

    def interrupted_play(d):
        raise KeyboardInterrupt()

    monkeypatch.setattr(run_module, "play", interrupted_play)
    code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)])
    assert code == 130
    stored = RC.read(run_dir)
    assert stored["stop"]["reason"] == "interrupted"
    rows = [turn["row"] for turn in stored["turns"]]
    assert "recovered" in rows, "the interrupted session's turn is recorded"


def test_cm_until_held_exits_by_the_origin(tmp_path, next_tree):
    """``--until`` held with origin passed and the checks ok: exit 0 (WR-6);
    a comma list is judged condition by condition; and the stop came right
    after the first act -- the record cannot be told apart from a
    never-held until unless the position is the held one."""
    script = tmp_path / "exit.toml"
    script.write_text(EXIT_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [SHIP_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home),
                            "--until", "condition=ready,next=workflow"],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "until", record["stop"]
    assert done.returncode == 0, done.stdout + done.stderr
    # the stop came right after the first act: one turn, the build's
    # snapshot and the turn's own, and the until held on the acted snapshot
    turns = [turn for turn in record["turns"] if turn["attempt"] is not None]
    assert len(turns) == 1, [turn["row"] for turn in record["turns"]]
    assert record["snapshots"] == 2
    assert turns[0]["snapshot"] == 1


def test_cm_until_never_held_is_reported(tmp_path, next_tree):
    """A script that ends with ``--until`` never held is the done row of
    3.1: reason empty, the detail named here and on standard error -- never
    the reason 'until', which is an until that held (WR-6)."""
    script = tmp_path / "exit.toml"
    script.write_text(EXIT_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [SHIP_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home),
                            "--until", "next=done"],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["state"] == "done", record["state"]
    assert record["stop"]["reason"] == "", record["stop"]
    assert "never held" in record["stop"]["detail"]
    assert "--until next=done" in record["stop"]["detail"]
    assert "never held" in done.stderr
    # 3.1 prints a resume only for a stop (WR-C2-6): a done row carries none
    assert record["stop"]["resume"] == "", record["stop"]
    # the done path's exit, as 3.1 reads: origin and the checks decide
    assert done.returncode == 0, done.stdout + done.stderr


def test_cm_commit_row_through_w(tmp_path, next_tree):
    """WR-1: a ``commit`` row plays -- the attempt is ``null``, the exit
    code 0, and the branch moved in the snapshot and at the origin."""
    script = tmp_path / "mark.toml"
    script.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "mark"
  act = "commit"
  text = "tally/audit.py=audit"
""", encoding="utf-8")
    run_dir = tmp_path / "run"
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    # WR-C1-1: the stand-in is passed -- the caller's real `claude` (and its
    # HOME) is never started, whatever the caller's PATH holds.
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["state"] in ("stopped", "done"), done.stdout + done.stderr
    commit = [turn for turn in record["turns"] if turn["act"] == "commit"][0]
    assert commit["attempt"] is None and commit["exit_code"] == 0
    snapshot = json.loads((run_dir / "snapshots" /
                           f"{commit['snapshot']}.json").read_text())
    assert "heads/main" in snapshot["heads"]
    import subprocess as sp

    pushed = sp.run(["git", "rev-parse", "refs/heads/main"],
                    cwd=run_dir / "origin.git", capture_output=True, text=True)
    assert pushed.returncode == 0
    assert snapshot["heads"]["heads/main"] == pushed.stdout.strip(), (
        "the commit row's branch moved at the origin.git")
    moved = run_dir / "project" / "tally" / "audit.py"
    assert moved.is_file()


def test_the_watch_passes_a_pull_through_w(tmp_path, next_tree):
    """``dr::watch`` through ``C`` and ``W`` (WR-2): the session's ``gh``
    calls reach the double -- ``GH_DOUBLE_STATE`` rides the probe's env --
    and the pull the session opened gets the watch's pass."""
    script = tmp_path / "exit.toml"
    script.write_text(EXIT_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [{
        "match": "begin the shipped launch",
        "acts": [{"init": ["--fresh"]},
                 {"pull": {"title": "the proof's pull request"}},
                 {"evidence": {}}],
        "result": {"subtype": "success", "is_error": False, "num_turns": 1,
                   "total_cost_usd": 0.1, "session_id": "s-pull"}}])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    turns = [turn for turn in record["turns"] if turn["attempt"] is not None]
    assert turns and turns[0]["exit_code"] == 0, done.stdout + done.stderr
    state = json.loads((run_dir / "gh-double" / "state.json").read_text())
    assert state.get("checks", {}).get("1"), (
        "the pull the session opened got the watch's pass")
    assert record["kept"] >= 1, (
        "the evidence the session wrote is under kept/ (D4; the kept count)")


def test_cm_say_types_into_the_driving_session(tmp_path, next_tree):
    """``cm::flags``: the printed ``--say`` remedy, run as a person would:
    the say turn goes into the driving session (WR-7)."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY,
                                   {"match": "extend the brief",
                                    "acts": [],
                                    "result": {"subtype": "success",
                                               "is_error": False, "num_turns": 1,
                                               "total_cost_usd": 0.01}},
                                   DECIDE_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home),
                            "--say", "extend the brief"],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    says = [turn for turn in record["turns"] if turn["row"] == "say"]
    assert says, done.stdout + done.stderr
    assert says[0]["into"] == record["turns"][0]["session_id"]
    command = json.loads((run_dir / "attempt-2" / "command.json").read_text())
    assert "--resume" in command["argv"]


def test_cm_assert_only_without_a_record(tmp_path, next_tree):
    """``--assert-only`` with no record to judge refuses with exit 2 and
    starts nothing (WR-8); the refusal is the assert-only one, and the
    stand-in is passed so the caller's real ``claude`` never starts
    (WR-C1-1)."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "fresh"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--assert-only",
                            "--claude", str(wrapper), "--claude-home", str(home)], {})
    assert done.returncode == 2, done.stdout + done.stderr
    assert "no proof.json" in done.stderr, done.stderr
    assert not (run_dir / "project").exists()
    assert not (run_dir / "proof.json").is_file()
    # the remedy, typed as a person would: play the proof, then judge it --
    # the --assert-only call on that --dir no longer says 'no proof.json'
    # (WR-9 part 4)
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    played = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                              str(wrapper), "--claude-home", str(home)],
                  {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                   "PYTHONDONTWRITEBYTECODE": "1"})
    assert (run_dir / "proof.json").is_file(), played.stdout + played.stderr
    judged = _run(next_tree, [str(script), "--dir", str(run_dir), "--assert-only",
                              "--claude", str(wrapper), "--claude-home", str(home)],
                  {})
    assert "no proof.json" not in judged.stderr, judged.stderr


def test_cm_resume_restores_the_driver_state(tmp_path, next_tree):
    """``cm::resume`` extended (WR-5), one guarded part at a time: the
    snapshots are not rewritten; the total is the sum of each session's
    largest figure, a resumed session never booked twice; the refusals
    already counted are not counted again; the first turn after the resume
    goes into the restored driving session; a roster run resumed without
    --tier keeps its tier and its total; the stored commit and dirty pair
    is reused (WR-10); and the printed resume line -- always with --dir --
    runs."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    # one session id across the resume: the reply into it reports the
    # session's running total (ORCH-189), so a doubled replay would show
    start_entry = {**START_ENTRY, "result": {**START_ENTRY["result"],
                                             "session_id": "s-a"}}
    decide_entry = {**DECIDE_ENTRY, "result": {**DECIDE_ENTRY["result"],
                                               "session_id": "s-a",
                                               "total_cost_usd": 0.6}}
    hold_entry = {"match": "hold on a moment",
                  "acts": [],
                  "result": {"subtype": "success", "is_error": False,
                             "num_turns": 1, "total_cost_usd": 0.8,
                             "session_id": "s-b"}}
    world = _world_file(tmp_path, [start_entry, decide_entry])
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    assert record["state"] == "stopped"
    snapshot_one = (run_dir / "snapshots" / "1.json").read_bytes()
    # the resume's past: a roster tier and total to keep, a named watch
    # fault, and the stored commit pair (WR-10); the record's turns stand
    # whole, and the resumed call's own session is another one (s-b), so
    # the totals hold only what the Bookkeeper replayed (WR-5 part 2)
    weakened = {**record,
                "tier": "roster", "total_usd": 30.0,
                "watch_faults": ["the double's state was unreadable: injected"]}
    (run_dir / "proof.json").write_text(json.dumps(weakened), encoding="utf-8")
    stored = json.loads((run_dir / "run.json").read_text())
    stored["commit"], stored["dirty"] = "b" * 40, True
    (run_dir / "run.json").write_text(json.dumps(stored), encoding="utf-8")
    world.write_text(json.dumps({"entries": [hold_entry], "taken": []}),
                     encoding="utf-8")
    second = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                              str(wrapper), "--claude-home", str(home),
                              "--say", "hold on a moment"], env)
    restored = RC.read(run_dir)
    assert (run_dir / "snapshots" / "1.json").read_bytes() == snapshot_one, (
        "a resume never rewrites the snapshots the first run took")
    assert any("injected" in f for f in restored["watch_faults"])
    assert restored["snapshots"] > record["snapshots"]
    # WR-5 part 2: the exact total is the sum of each session's largest
    # figure -- a replayed maximum is not booked twice
    from tests.e2e import probe as pb

    figures = {}
    for entry in pb.run_record(run_dir).get("attempts", []):
        sid = str(entry.get("session_id") or "")
        figure = float(entry.get("cost_usd") or 0.0)
        figures[sid] = max(figures.get(sid, 0.0), figure) if sid \
            else figures.get("", 0.0) + figure
    assert restored["totals"]["cost_usd"] == pytest.approx(
        round(sum(figures.values()), 4)), (
        f"{restored['totals']['cost_usd']} against {figures}")
    # WR-5 part 4: the first turn after the resume goes into the restored
    # session -- the say turn's `into` names it
    says = [turn for turn in restored["turns"] if turn["row"] == "say"]
    assert says and says[-1]["into"] == "s-a", says
    # WR-5 part 8: the resumed run keeps the run's tier and total
    assert restored["tier"] == "roster"
    assert restored["total_usd"] == 30.0
    # WR-10: the commit and dirty pair stored with the copy is reused
    assert restored["commit"] == "b" * 40 and restored["dirty"] is True
    # the printed resume line runs, and it names the run's --dir (WR-12);
    # the stand-in's flags are appended, so no real claude starts (WR-C1-1)
    prefixed = [one for one in second.stderr.splitlines()
                if one.startswith("stop.resume: ")]
    assert prefixed, second.stderr
    line = prefixed[-1][len("stop.resume: "):]
    assert "--dir" in line and str(run_dir) in line
    standin = f"{line} --claude {wrapper} --claude-home {home}"
    done = subprocess.run(["sh", "-c", standin], cwd=next_tree,
                          capture_output=True, text=True,
                          env={**os.environ, **env}, timeout=600)
    assert done.returncode in (0, 1), done.stdout + done.stderr
    again = RC.read(run_dir)
    assert again["state"] in ("stopped", "done")


def test_cm_restore_rebuilds_the_refusal_counts(tmp_path, next_tree):
    """WR-5 part 3: the refusals the record already counted are restored,
    so a resumed session's folder -- which repeats its earlier records --
    does not count them again."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    record = {
        "snapshots": 3, "watch_faults": [], "tier": "cheap", "total_usd": 9.0,
        "turns": [
            {"n": 1, "phase": "go", "row": "start", "act": "session",
             "prompt": "p", "into": "", "session_id": "s-a", "attempt": 1,
             "tools": "", "workflow": "", "decision": None, "exit_code": 0,
             "killed": False, "seconds": 1.0, "cost_usd": 0.4,
             "agent_starts": 0, "denials": 0, "refused_steps": 2,
             "runs": [], "origin": {"state": "passed", "reason": "held"},
             "expect": "", "snapshot": 1},
            {"n": 2, "phase": "go", "row": "decide", "act": "reply",
             "prompt": "p", "into": "s-a", "session_id": "s-a", "attempt": 2,
             "tools": "", "workflow": "", "decision": {"id": "brief",
                                                       "kind": "brief",
                                                       "choice": "approve"},
             "exit_code": 0, "killed": False, "seconds": 1.0, "cost_usd": 0.2,
             "agent_starts": 0, "denials": 0, "refused_steps": 3,
             "runs": [], "origin": {"state": "passed", "reason": "held"},
             "expect": "", "snapshot": 2},
        ],
    }
    script_obj = run_module.SC.load(script)
    driver = run_module._driver(
        run_module._parse([str(script), "--dir", str(tmp_path / "run"),
                           "--claude", str(tmp_path / "stand-in"),
                           "--claude-home", str(tmp_path / "home")]),
        script_obj, tmp_path / "run", {}, record, raises=None, until=[])
    assert driver._refused_seen == {"s-a": 5}, driver._refused_seen
    assert driver.newest_self_ended == "s-a"


def test_cm_five_attempts_of_one_session(tmp_path, next_tree):
    """Five attempts of one session id with running totals (ORCH-189,
    WR-24): the record's sum is the largest figure, never the plain sum."""
    entries = []
    for n in range(1, 6):
        entries.append({
            "match": f"turn {n} of the session",
            "acts": [] if n > 1 else [{"init": ["--fresh"]}],
            "result": {"subtype": "success", "is_error": False, "num_turns": 1,
                       "total_cost_usd": round(0.2 * n, 4),
                       "session_id": "s-long"}})
    openings = "\n".join(
        f'  [[phase.open]]\n  id = "row-{n}"\n  act = "session"\n'
        f'  text = "turn {n} of the session"\n  caps = "w"\n'
        for n in range(1, 6))
    script = tmp_path / "long.toml"
    script.write_text(f"""
proof = "long"
recipe = "empty"
max_turns = 12

[caps.w]
usd = {{ cheap = 9.0, "*" = 9.0 }}
minutes = {{ cheap = 5, "*" = 5 }}
tools = "story"

[[phase]]
name = "go"
goal = ["next=done"]
caps = "w"

{openings}""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, entries)
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    five = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert five.returncode in (0, 1, 130), five.stdout + five.stderr
    assert record["totals"]["cost_usd"] == pytest.approx(1.0), (
        "the largest running figure, not the plain sum")
    from tests.e2e import probe as pb

    plain = sum(float(a.get("cost_usd") or 0.0)
                for a in pb.run_record(run_dir).get("attempts", []))
    assert plain == pytest.approx(3.0), "the attempts carry the running totals"
    sessions = [t for t in record["turns"] if t["attempt"] is not None]
    assert len(sessions) >= 5
    assert [t["cost_usd"] for t in sessions[:5]] == [0.2, 0.2, 0.2, 0.2, 0.2], (
        "each turn carries what that turn spent, not the session's running total")


def test_cm_terminal_row_runs_as_the_person(tmp_path, next_tree):
    """The pty of 3.3 fact 1: ``vsdd config set`` answers only a person, so
    the terminal row runs over a pseudo-terminal and the configuration is
    written."""
    script = tmp_path / "cfg.toml"
    script.write_text("""
proof = "cfg"
recipe = "empty"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["condition=none"]
caps = "w"

  [[phase.open]]
  id = "start"
  act = "session"
  text = "begin the shipped launch"
  caps = "w"

  [[phase.open]]
  id = "delivery"
  act = "terminal"
  text = "vsdd config set delivery.mode local"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [SHIP_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    terminal = [turn for turn in record["turns"] if turn["act"] == "terminal"][0]
    assert terminal["exit_code"] == 0, done.stdout + done.stderr
    written = (run_dir / "project" / ".factory" / "factory.toml").read_text(
        encoding="utf-8")
    assert "local" in written
    # the session's PATH entry names the run's plugin copy (cm::paths, 4.2)
    command = json.loads((run_dir / "attempt-1" / "command.json").read_text())
    assert command["path_entry"] == str(run_dir / "plugin" / "bin")


def test_cm_dir_refusal_for_a_foreign_directory(tmp_path, next_tree):
    """A ``--dir`` of a directory that is no run's and holds files is
    refused with exit 2, nothing made."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    (foreign / "kept.txt").write_text("x", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    # the stand-in rides every call of the driver, also where a refusal is
    # expected before any session (WR-C1-1)
    done = _run(next_tree, [str(script), "--dir", str(foreign), "--claude",
                            str(wrapper), "--claude-home", str(home)], {})
    assert done.returncode == 2, done.stdout + done.stderr
    assert "--dir refused" in done.stderr
    assert (foreign / "kept.txt").is_file(), "nothing in the directory changed"
    # the remedy, typed as a person would: the same command with a new
    # empty --dir gets past this refusal (WR-9 part 4) -- the play moves on
    # and makes the run's own record
    remedy = _run(next_tree, [str(script), "--dir", str(tmp_path / "fresh"),
                              "--claude", str(wrapper), "--claude-home", str(home)],
                  {})
    assert "--dir refused" not in remedy.stderr, remedy.stderr
    assert (tmp_path / "fresh" / "proof.json").is_file()


def test_cm_drift_refusal(tmp_path, next_tree, monkeypatch, capsys):
    """A drifted build is refused before anything is made (the remedy: run
    ``tools/build.py``). The drift is the harness's own answer,
    monkeypatched in this process: ``main`` runs in it, so no tree file
    changes and no second build check runs. The stand-in is passed (WR-C1-1),
    so the refusal is the drift's whatever the caller's PATH holds."""
    monkeypatch.setattr(run_module.RN, "build_drift", lambda: "py/vsdd/x.py")
    monkeypatch.setattr(run_module.RN, "claude_version", lambda b: "9.9.9")
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)])
    assert code == 2
    spoken = capsys.readouterr().err
    assert "build drifted" in spoken
    assert "claude is missing" not in spoken
    assert not (run_dir / "project").exists()
    # the remedy, run as a person would: the build is made again -- the
    # monkeypatched drift cleared -- and the call gets past this refusal
    # and makes the run's own record (WR-9 part 4)
    monkeypatch.setattr(run_module.RN, "build_drift", lambda: "")
    code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)])
    spoken = capsys.readouterr().err
    assert "build drifted" not in spoken, spoken
    assert (run_dir / "proof.json").is_file()


def test_cm_no_git_checkout_refusal(tmp_path, next_tree, monkeypatch, capsys):
    """3.1's refusal: a tree that is no git checkout cannot name the commit
    the plugin was copied from -- exit 2 before anything is made."""
    monkeypatch.setattr(run_module.RC, "commit_of", lambda source: ("", False))
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)])
    assert code == 2
    spoken = capsys.readouterr().err
    assert "no git checkout" in spoken
    assert "run from a git checkout of the repository" in spoken, spoken
    assert not (run_dir / "project").exists()
    # the remedy, run as a person would: a tree that IS a git checkout --
    # the monkeypatch undone, the real commit_of answers -- gets past the
    # refusal and makes the run's own record (WR-9 part 4)
    monkeypatch.undo()
    code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)])
    answer = capsys.readouterr()
    spoken = answer.out + answer.err
    assert code in (0, 1), spoken
    assert "no git checkout" not in spoken, spoken
    assert (run_dir / "proof.json").is_file()


def test_cm_dir_holding_another_proof_runs_the_remedy(tmp_path, next_tree):
    """3.1's refusal and its remedy: a ``--dir`` that holds another proof is
    refused; the printed remedy -- play that proof again -- gets past it."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "held"
    run_dir.mkdir()
    (run_dir / "proof.json").write_text(json.dumps({"proof": "another"}),
                                        encoding="utf-8")
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)], {})
    assert done.returncode == 2, done.stdout + done.stderr
    assert "holds the proof 'another'" in done.stderr
    assert "play 'another' again" in done.stderr, "the refusal names the remedy"
    # the remedy, run as a person would: play the named proof again
    other = tmp_path / "another.toml"
    other.write_text(SCRIPT.replace('proof = "tiny"', 'proof = "another"'),
                     encoding="utf-8")
    world = _world_file(tmp_path, [START_ENTRY])
    done = _run(next_tree, [str(other), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["proof"] == "another"
    assert record["state"] in ("stopped", "done"), done.stdout + done.stderr


def test_cm_claude_floor_refusal(tmp_path, next_tree):
    """A ``claude`` under the roster's floor is refused, naming the floor;
    the remedy -- pass --claude <binary> of the roster's age -- gets past
    it."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    old = tmp_path / "old-claude.sh"
    old.write_text("#!/bin/sh\necho 1.0.0\n", encoding="utf-8")
    old.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    world = _world_file(tmp_path, [START_ENTRY])
    done = _run(next_tree, [str(script), "--dir", str(tmp_path / "x"),
                            "--claude", str(old), "--claude-home", str(home)], {})
    assert done.returncode == 2, done.stdout + done.stderr
    assert "floor" in done.stderr
    assert not (tmp_path / "x" / "project").exists()
    # the remedy, typed as a person would: the stand-in answers for claude
    remedy = _run(next_tree, [str(script), "--dir", str(tmp_path / "xfloor"),
                              "--claude", str(wrapper), "--claude-home", str(home)],
                  {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                   "PYTHONDONTWRITEBYTECODE": "1"})
    assert "under the roster's floor" not in remedy.stderr, remedy.stderr
    assert RC.read(tmp_path / "xfloor")["state"] in ("stopped", "done")


def test_cm_default_claude_refused_under_a_test(tmp_path, next_tree):
    """WR-C1-1, the class of ORCH-417 and ORCH-420: under a test the
    command plays no default ``claude`` -- exit 2 with the sentence before
    the script is loaded, nothing made, and no program on the PATH asked
    for anything, so no test of this unit reaches the caller's claude even
    when its own break row drops the refusal."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    folder, (log, log_code) = _refusing_path(tmp_path)
    env = {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir)], env)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "the default claude is not played under a test" in done.stderr
    assert "--claude" in done.stderr and "--claude-home" in done.stderr, done.stderr
    # the record is empty: the refusal stands before anything is made
    assert not (run_dir / "proof.json").is_file()
    assert not (run_dir / "run.json").is_file()
    assert not (run_dir / "project").exists()
    # no program on the PATH was asked for anything -- neither stand-in's
    # log holds a call (with a refusal dropped, this test reads the next
    # refusal instead, and the log names the call that was made)
    assert _log_lines(log) == [], _log_lines(log)
    assert _log_lines(log_code) == [], _log_lines(log_code)
    # the refusal judges what the call gave (widen-proof-drivers-r2-C2-1),
    # never a comparison with the default's value: the parser's default is
    # None, and only after the refusal does main() resolve it to the
    # driver's DEFAULT_CLAUDE
    assert run_module._parse(["x"]).claude is None


def test_main_resolves_the_default_only_when_claude_is_none():
    """widen-proof-drivers-r3-C1-2, tightened by widen-proof-drivers-r3-C2-1:
    exactly one ``DEFAULT_CLAUDE`` name stands in main(), it is the value of
    an Assign to ``args.claude``, and that Assign stands directly in the
    BODY -- never the orelse -- of an ``args.claude is None`` test. An
    ``or`` would also swallow an explicit empty ``--claude ""`` outside a
    test, which meets the ``claude is missing`` refusal as before, and an
    ``else`` hides the resolution from the very guard it claims to keep.
    Read from the AST, so the resolution cannot quietly become the ``or``
    form again (``a or b`` parses to ast.BoolOp, not ast.BinOp) nor slip
    into an orelse."""
    import ast

    source = Path(run_module.__file__).read_text(encoding="utf-8")
    main = next(node for node in ast.walk(ast.parse(source))
                if isinstance(node, ast.FunctionDef) and node.name == "main")

    def assigns_args_claude(node: ast.AST) -> bool:
        return (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Attribute)
                and isinstance(node.targets[0].value, ast.Name)
                and node.targets[0].value.id == "args"
                and node.targets[0].attr == "claude")

    assignments = [node for node in ast.walk(main)
                   if assigns_args_claude(node)]
    assert assignments, "main assigns args.claude nowhere: no resolution"
    or_forms = [node for node in assignments
                if isinstance(node.value, ast.BoolOp)
                and isinstance(node.value.op, ast.Or)]
    assert not or_forms, (
        f"main resolves args.claude through an or (lines "
        f"{[node.lineno for node in or_forms]}): an explicit empty --claude "
        "would reach the default program instead of 'claude is missing'")
    names = [node for node in ast.walk(main)
             if isinstance(node, ast.Name) and node.id == "DEFAULT_CLAUDE"]
    resolutions = [node for node in assignments
                   if isinstance(node.value, ast.Name)
                   and node.value.id == "DEFAULT_CLAUDE"]
    assert len(names) == 1 and len(resolutions) == 1, (
        f"main names DEFAULT_CLAUDE {len(names)} times and assigns it to "
        f"args.claude {len(resolutions)} times, one resolution of each")

    def none_test(if_node: ast.If) -> bool:
        test = if_node.test
        return (isinstance(test, ast.Compare) and len(test.ops) == 1
                and isinstance(test.ops[0], ast.Is)
                and len(test.comparators) == 1
                and isinstance(test.comparators[0], ast.Constant)
                and test.comparators[0].value is None
                and isinstance(test.left, ast.Attribute)
                and isinstance(test.left.value, ast.Name)
                and test.left.value.id == "args"
                and test.left.attr == "claude"
                and any(inner is resolutions[0] for inner in if_node.body))

    guarded = any(
        isinstance(node, ast.If) and none_test(node)
        for node in ast.walk(main))
    assert guarded, ("the DEFAULT_CLAUDE resolution does not stand in the "
                     "body of an 'args.claude is None' test (the orelse is "
                     "not the guard)")


def test_the_tests_always_name_a_stand_in():
    """WR-C1-1, part 3, the class held by reading: every call of the
    command in this unit's test files names ``--claude`` AND
    ``--claude-home`` -- the refusal calls and the ``--list`` call
    included -- and every ``Driver(`` a test builds names ``claude_bin=``
    unless its test replaces the acts (a ``Recorder(``) or ``run_attempt``).
    The forms of the call are read equally: a ``subprocess.run(CMD + [...])``
    and a resume line played through ``sh -c`` must spell both flags too.
    The call is then recognised by shape as well (widen-proof-drivers-r2-
    C2-2): a ``CMD`` name in a join, a starred ``[*CMD, ...]``, the runner
    script's own path among the constants -- outside the ``_run`` helper,
    whose callers are read as ``_run`` calls -- spells both flags, whatever
    the spelling around it. And the class is measured, not only read: every
    test of these files runs under the autouse fixture of
    ``proof_drivers_world``, whose stand-ins first on the PATH refuse and
    log, and whose teardown fails the test they answered; each file pulls
    the fixture in by import, and this guard holds the pulling in.
    Whatever a future call forgets, a test cannot reach the caller's
    claude unnoticed."""
    import ast

    root = Path(run_module.NEXT) / "tests"
    seen = sorted(path for path in root.rglob("test_*.py")
                  if "proof_drivers" in path.name)
    assert seen, "the scan found no test file: the rule reads nothing"
    # widen-proof-drivers-r2-C2-2: every test of the six unit files and of
    # the cross file this unit holds runs under the stand-in fixture, and
    # each file pulls it in by an import of its own (a conftest is not the
    # files' to hold) -- proof_green keeps the wrapper only and is no file
    # of this round
    watched = [path for path in seen if path.parent.name == "unit"
               or path.name == "test_proof_drivers__origin_api_error.py"]
    assert watched, "the fixture covers no file: the rule reads nothing"
    for path in watched:
        pulled = any(
            isinstance(node, ast.ImportFrom)
            and node.module == "tests.unit.proof_drivers_world"
            and any(alias.name == "claude_stand_ins_on_path"
                    for alias in node.names)
            for node in ast.parse(path.read_text(encoding="utf-8")).body)
        assert pulled, (f"{path.name} imports no claude_stand_ins_on_path: "
                        "a test of the proof drivers runs unheld by the "
                        "PATH stand-ins")
    problems: list[str] = []
    for path in seen:
        problems.extend(_call_problems(path.read_text(encoding="utf-8"),
                                       path.name))
    assert not problems, "calls of the command without the stand-in: " \
                         + "; ".join(problems)




def test_cm_a_loop_turn_carries_the_phase_caps(tmp_path, next_tree):
    """WR-3: the decide turn's command.json carries the phase's
    ``--max-budget-usd`` and ``--allowedTools`` -- a loop turn is never
    played uncapped (the minutes ride the driver's own limit, guarded by
    ``dr``: test_a_loop_turns_session_carries_the_caps)."""
    script = tmp_path / "tiny.toml"
    script.write_text(SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    decide = [turn for turn in record["turns"] if turn["row"] == "decide"][0]
    assert decide["row"] == "decide", done.stdout + done.stderr + str(record["stop"])
    command = json.loads((run_dir / f"attempt-{decide['attempt']}" /
                          "command.json").read_text())
    argv = command["argv"]
    assert "--max-budget-usd" in argv, argv
    assert float(argv[argv.index("--max-budget-usd") + 1]) == 1.0, argv
    from tests.e2e.probes.story import ALLOWED_TOOLS

    assert "--allowedTools" in argv
    assert argv[argv.index("--allowedTools") + 1] == ALLOWED_TOOLS


def test_cm_decide_stops_session_and_snapshots(tmp_path, next_tree):
    """WR-11: the snapshot is taken after an act that stops the run -- the
    decide turn's snapshot is n and ``snapshots/n.json`` stands."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    decide_exit = dict(DECIDE_ENTRY)
    decide_exit["acts"] = [{"expand": {}}, {"exit": 3}]
    world = _world_file(tmp_path, [START_ENTRY, decide_exit])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "session", (
        done.stdout + done.stderr + json.dumps(record["stop"]))
    decide = [turn for turn in record["turns"] if turn["row"] == "decide"][0]
    assert (run_dir / "snapshots" / f"{decide['snapshot']}.json").is_file(), (
        "the snapshot after the stopped act stands")
    assert decide["snapshot"] == len(
        [turn for turn in record["turns"] if turn["attempt"] is not None])


def test_cm_say_typed_once_per_call(tmp_path, next_tree):
    """WR-7 and WR-C1-4: the printed ``--say`` remedy is typed once per
    call -- the resume that runs the printed line types it again, and a
    refused decide answers ``needs_person`` with the remedy, so the line
    can be run again."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    refused_decide = {"match": "/vsdd-factory:decide",
                      "acts": [{"expand": {"args": "brief approve digest=stale"}}],
                      "result": {"subtype": "success", "is_error": False,
                                 "num_turns": 1, "total_cost_usd": 0.02}}
    say_entry = {"match": "extend the brief", "acts": [],
                 "result": {"subtype": "success", "is_error": False,
                            "num_turns": 1, "total_cost_usd": 0.01}}
    env = {"PROOF_WORLD": "", "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    # the first call: --say types once, then the refused decide answers
    # needs_person with the --say remedy in the printed resume line
    env["PROOF_WORLD"] = str(_world_file(
        tmp_path, [START_ENTRY, say_entry, refused_decide]))
    first = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                             str(wrapper), "--claude-home", str(home),
                             "--say", "extend the brief"], env)
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "needs_person", (
        first.stdout + first.stderr + json.dumps(record["stop"]))
    assert sum(1 for turn in record["turns"] if turn["row"] == "say") == 1
    line = record["stop"]["resume"]
    assert "--say" in line, line
    # the second and third calls run the printed line, each typing --say;
    # the stand-in's flags are appended, so no real claude starts (WR-C1-1)
    for expected in (2, 3):
        env["PROOF_WORLD"] = str(_world_file(tmp_path, [refused_decide]))
        standin = f"{line} --claude {wrapper} --claude-home {home}"
        done = subprocess.run(["sh", "-c", standin], cwd=next_tree,
                              capture_output=True, text=True,
                              env={**os.environ, **env}, timeout=600)
        record = RC.read(run_dir)
        typed = sum(1 for turn in record["turns"] if turn["row"] == "say")
        assert typed == expected, (
            done.stdout + done.stderr + f" say turns: {typed}")
        assert record["stop"]["reason"] == "needs_person", record["stop"]
        line = record["stop"]["resume"]
        assert "--say" in line, line


def test_cm_resume_line_round_trips(tmp_path, next_tree):
    """WR-12: ``stop.resume`` in the record equals the printed line, and
    the line -- both paths spelled through ``shlex.quote`` -- runs: a run
    directory whose name holds a space, and, through the function itself,
    one whose name holds a quote."""
    import shlex

    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "a spaced run"
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)],
                {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
                 "PYTHONDONTWRITEBYTECODE": "1"})
    record = RC.read(run_dir)
    assert record["state"] == "stopped"
    prefixed = [one for one in done.stderr.splitlines()
                if one.startswith("stop.resume: ")]
    assert prefixed, done.stderr
    line = prefixed[-1][len("stop.resume: "):]
    assert record["stop"]["resume"] == line, (
        f"record: {record['stop']['resume']!r}\nprinted: {line!r}")
    argv = shlex.split(line)
    assert argv[argv.index("--dir") + 1] == str(run_dir)
    standin = f"{line} --claude {wrapper} --claude-home {home}"
    again = subprocess.run(["sh", "-c", standin], cwd=next_tree,
                           capture_output=True, text=True, timeout=600)
    assert again.returncode in (0, 1, 2), again.stdout + again.stderr
    # and a run directory whose name holds a quote (the loader's grammar
    # refuses to play one -- load.py's REFUSED_CHARACTERS -- so the
    # function is judged on itself): the line it prints still splits
    quoted = tmp_path / "it's run"
    script_obj = run_module.SC.load(script)
    driver = run_module.Driver(script=script_obj, run_dir=quoted,
                               claude_bin=str(wrapper))
    built = run_module._resume_line(driver, run_module.Stop("total"))
    parts = shlex.split(built)
    assert parts[parts.index("--dir") + 1] == str(quoted), built


def test_cm_keyboardinterrupt_recovers(tmp_path, next_tree, monkeypatch):
    """WR-24: the KeyboardInterrupt handler's own ``_recover`` records the
    session that was running when the signal landed -- a session turned
    away while it ran, the record unchanged, becomes a turn ``recovered``."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    world = _world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY])
    env = {"PROOF_WORLD": str(world), "CLAUDE_CONFIG_DIR": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    before = RC.read(run_dir)
    assert before["state"] == "stopped"
    assert not [turn for turn in before["turns"] if turn["row"] == "recovered"]
    attempts_before = len(before["turns"])

    def interrupted(d):
        d.play_say("hold the line", d.phase())
        d.turns.pop()  # the kill landed before the act's turn was settled
        raise KeyboardInterrupt()

    monkeypatch.setattr(run_module, "play", interrupted)
    holding = _world_file(tmp_path, [{"match": "hold the line", "acts": [],
                                      "result": {"subtype": "success",
                                                 "is_error": False,
                                                 "num_turns": 1,
                                                 "total_cost_usd": 0.01,
                                                 "session_id": "s-hold"}}])
    # main reads its world from the process environment; name the holding
    # world there, run main in this process, and clean up after
    os.environ["PROOF_WORLD"] = str(holding)
    try:
        code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                                str(wrapper), "--claude-home", str(home)])
    finally:
        os.environ.pop("PROOF_WORLD", None)
    assert code == 130
    stored = RC.read(run_dir)
    assert stored["stop"]["reason"] == "interrupted"
    recovered = [turn for turn in stored["turns"] if turn["row"] == "recovered"]
    assert len(recovered) == 1, (
        "exactly the session that was running when the signal landed")
    assert len(stored["turns"]) == attempts_before + 1
    assert recovered[0]["session_id"] == "s-hold"
    assert [turn["n"] for turn in stored["turns"]] == list(
        range(1, len(stored["turns"]) + 1))


def test_cm_push_failure_stops_terminal(tmp_path, next_tree):
    """WR-C1-2: a failing git step of a ``commit`` row is a stop
    ``terminal`` with the failing step named -- the record is written, and
    main ends in no traceback."""
    script = tmp_path / "mark.toml"
    script.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "begin"
  act = "session"
  text = "start the project"
  caps = "w"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    # the upstream is unreachable: the commit row's push fails
    import subprocess as sp

    sp.run(["git", "remote", "set-url", "origin", "/nowhere/absent.git"],
           cwd=run_dir / "project", capture_output=True, check=True)
    # the resume script is named for its proof (SC.load holds `proof` to the
    # file's stem): a second directory, the same stem
    second = tmp_path / "second"
    second.mkdir()
    resume = second / "mark.toml"
    resume.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "ship"
  act = "commit"
  text = "tally/audit.py=audit"
""", encoding="utf-8")
    done = _run(next_tree, [str(resume), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)], env)
    stored = RC.read(run_dir)
    assert stored["stop"]["reason"] == "terminal", (
        done.stdout + done.stderr + json.dumps(stored["stop"]))
    assert "push" in stored["stop"]["detail"], stored["stop"]
    assert done.returncode == 1
    # WR-C1-2: the commit turn's exit_code is the failing step's code
    commit_turn = [turn for turn in stored["turns"] if turn["act"] == "commit"][0]
    pushed_code = commit_turn["exit_code"]
    assert isinstance(pushed_code, int) and pushed_code != 0, (
        f"exit_code {pushed_code!r}: the failing step's return code stands "
        "in the turn, not the null the turn was made with")


def test_cm_api_error_stops_the_first_session(tmp_path, next_tree):
    """ORCH-370, this unit's part: a session the platform ended on a server
    error before its first model answer stops the run ``api_error`` -- at
    the FIRST such session, exit 1, the detail naming the status and the
    attempt, resumable by ``--dir`` so the next call plays the same row
    again. A session that ended on a server error AFTER its run record
    stands is judged by its records as today: no ``api_error`` stop, and
    the turn's origin verdict is the one its records earned."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    dead = {"match": "start the project", "acts": [],
            "result": {"subtype": "success", "is_error": False, "num_turns": 0,
                       "total_cost_usd": 0.0, "session_id": "s-dead",
                       "terminal_reason": "api_error"}}
    env = {"CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    env["PROOF_WORLD"] = str(_world_file(tmp_path, [dead]))
    first = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                             str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "api_error", (
        first.stdout + first.stderr + json.dumps(record["stop"]))
    assert "attempt-1" in record["stop"]["detail"], record["stop"]
    assert "api_error" in record["stop"]["detail"], record["stop"]
    assert first.returncode == 1
    assert "--say" not in record["stop"]["resume"], record["stop"]["resume"]
    assert "--dir" in record["stop"]["resume"]
    # the resume plays the same row once more, it holds, and the run moves
    # on: exactly two `start` turns, then the next row (WR-C2-1 -- the row
    # is not played again and again until the caps bite)
    env["PROOF_WORLD"] = str(_world_file(tmp_path, [START_ENTRY, DECIDE_ENTRY]))
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    resumed = RC.read(run_dir)
    rows = [turn["row"] for turn in resumed["turns"]]
    assert rows[:3] == ["start", "start", "decide"], (
        rows + [resumed["stop"], json.dumps(resumed["totals"])])
    # a server error AFTER the session's run record stands is judged by the
    # records: the origin verdict stands, the stop is the answer's own
    exit_script = tmp_path / "exit.toml"
    exit_script.write_text(EXIT_SCRIPT, encoding="utf-8")
    after = {"match": "begin the shipped launch",
             "acts": [{"init": ["--fresh"]}, {"world": {"plugin_script": True}}],
             "result": {"subtype": "success", "is_error": True,
                        "api_error_status": "529",
                        "modelUsage": {"input_tokens": 3, "output_tokens": 1},
                        "num_turns": 1, "total_cost_usd": 0.1,
                        "session_id": "s-after"}}
    other = tmp_path / "run-after"
    env["PROOF_WORLD"] = str(_world_file(tmp_path, [after]))
    done = _run(next_tree, [str(exit_script), "--dir", str(other), "--claude",
                            str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(other)
    assert record["stop"]["reason"] == "session", (
        done.stdout + done.stderr + json.dumps(record["stop"]))
    turns = [turn for turn in record["turns"] if turn["attempt"] is not None]
    assert turns and turns[0]["origin"] == {"state": "passed", "reason": "held"}, (
        turns[0]["origin"] if turns else record["turns"])


def test_cm_total_stop_before_an_opening_row(tmp_path, next_tree):
    """WR-C1-3: a stop raised before the act -- here ``total`` before a
    decide turn -- must not write the new snapshot number onto the turn
    before it: the last turn is stamped only when the act appended it."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT.replace(
        '  text = "start the project"\n  caps = "w"',
        '  text = "start the project"\n  caps = "w"\n'
        '  [[phase.open]]\n  id = "more"\n  act = "session"\n'
        '  text = "tell me more"\n  caps = "w"'), encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    more = {"match": "tell me more", "acts": [],
            "result": {"subtype": "success", "is_error": False, "num_turns": 1,
                       "total_cost_usd": 0.01}}
    env = {"PROOF_WORLD": str(_world_file(tmp_path, [START_ENTRY, more,
                                                     DECIDE_ENTRY])),
           "CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    assert record["state"] == "stopped"
    rows = [turn["row"] for turn in record["turns"]]
    assert rows == ["start", "more", "decide", "drive"], rows
    stamp_taken = record["turns"][-1]["snapshot"]
    # the resume: the booked sum plus the next session's cap pass the total,
    # so the next drive's _before_session stops before the act appends a turn
    resumed = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                               str(wrapper), "--claude-home", str(home),
                               "--total", "0.5"], env)
    stored = RC.read(run_dir)
    assert stored["stop"]["reason"] == "total", (
        resumed.stdout + resumed.stderr + json.dumps(stored["stop"]))
    assert stored["turns"][-1]["row"] == "drive"
    assert stored["turns"][-1]["snapshot"] == stamp_taken, (
        "a stop before the act leaves the turn before it as it stood")
    assert "--total" in stored["stop"]["resume"]


def test_cm_refusals_without_claude_on_the_path(tmp_path, next_tree):
    """WR-C1-1: the tests that pass ``--claude`` hold when no ``claude``
    resolves on the PATH at all -- the commit row plays through the
    stand-in, and the assert-only refusal is the assert-only one."""
    script = tmp_path / "mark.toml"
    script.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "mark"
  act = "commit"
  text = "tally/audit.py=audit"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    slim_bin = tmp_path / "bin"
    slim_bin.mkdir()
    # co-final-product-160-C1-2: uv alone is linked into the folder -- a
    # PATH built here names no folder of uv's own (ORCH-1028), so the
    # person's real claude stays unreachable, and the test's name holds
    # by measure, not by the queue's cover
    os.symlink(shutil.which("uv"), slim_bin / "uv")
    slim = f"{slim_bin}:/usr/bin:/bin"
    assert shutil.which("claude", path=slim) is None, slim
    assert shutil.which("claude-code", path=slim) is None, slim
    env = {"CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1",
           "PATH": slim}
    done = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)], env)
    record = RC.read(run_dir)
    commit = [turn for turn in record["turns"] if turn["act"] == "commit"][0]
    assert commit["exit_code"] == 0, done.stdout + done.stderr
    fresh = tmp_path / "fresh"
    done = _run(next_tree, [str(script), "--dir", str(fresh), "--assert-only",
                            "--claude", str(wrapper), "--claude-home",
                            str(home)], env)
    assert done.returncode == 2 and "no proof.json" in done.stderr, done.stderr
    assert not (fresh / "project").exists()


def test_cm_the_commit_act_reads_no_stdin(tmp_path, next_tree):
    """WR-22's closed standard input, held by a test (WR-C2-5): the commit
    act's git steps run with a closed standard input -- every ``git`` the
    act starts sees a character device on its fd 0, though the command is
    handed a pipe. The observer is a ``git`` stub on the PATH that logs the
    kind of its own standard input and execs the real one."""
    script = tmp_path / "mark.toml"
    script.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "begin"
  act = "session"
  text = "start the project"
  caps = "w"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    env = {"CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1",
           "PROOF_WORLD": str(_world_file(tmp_path, [START_ENTRY]))}
    _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                     str(wrapper), "--claude-home", str(home)], env)
    # the observing stub: the kind of fd 0 per git call, onto the disk
    import shutil as _shutil

    seen = tmp_path / "git-stdin-kinds.txt"
    stub_dir = tmp_path / "git-stub"
    stub_dir.mkdir(exist_ok=True)
    real = _shutil.which("git")
    assert real, "no git on the PATH"
    stub = stub_dir / "git"
    stub.write_text(
        f"#!{sys.executable}\n"
        "import os, stat, sys\n"
        "mode = os.fstat(0).st_mode\n"
        "kind = \"fifo\" if stat.S_ISFIFO(mode) else ("
        "\"char\" if stat.S_ISCHR(mode) else \"other\")\n"
        f"open({str(seen)!r}, \"a\").write("
        "kind + \" \" + \" \".join(sys.argv[1:]) + \"\\n\")\n"
        f"os.execv({real!r}, [\"git\", *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    stub.chmod(0o755)
    # the resume plays the commit row (a second script, the same stem --
    # SC.load holds `proof` to the stem); the caller's line rides stdin
    resume = tmp_path / "second"
    resume.mkdir()
    ship = resume / "mark.toml"
    ship.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "ship"
  act = "commit"
  text = "tally/audit.py=audit"
""", encoding="utf-8")
    stub_env = {**os.environ, **env,
                "PATH": f"{stub_dir}{os.pathsep}{os.environ['PATH']}"}
    done = subprocess.run(
        CMD + [str(ship), "--dir", str(run_dir), "--claude", str(wrapper),
               "--claude-home", str(home)],
        cwd=next_tree, capture_output=True, text=True, env=stub_env,
        input="a line the caller typed\n", timeout=600, check=False)
    record = RC.read(run_dir)
    commit = [turn for turn in record["turns"] if turn["act"] == "commit"][0]
    assert commit["exit_code"] == 0, done.stdout + done.stderr
    assert (run_dir / "project" / "tally" / "audit.py").is_file()
    seen_lines = [
        line for line in seen.read_text(encoding="utf-8").splitlines()
        if (" add --" in f" {line}" or " commit" in line
            or "rev-parse --abbrev-ref" in line or " push" in line)
    ]
    assert seen_lines, "the stub logged no git call of the commit act"
    kinds = [line.split(" ", 1)[0] for line in seen_lines]
    assert all(kind == "char" for kind in kinds), (
        f"the commit act's git steps saw {seen_lines} on their standard "
        "input -- the caller's pipe reached them")


def test_cm_resume_line_quotes_the_tree(tmp_path, next_tree, monkeypatch):
    """WR-12's other half (WR-C2-5): the ``cd`` of the printed resume line
    quotes the tree's path, so a checkout whose name holds a space and a
    quote prints a line that runs."""
    import shlex

    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT, encoding="utf-8")
    wrapper = _wrapper(tmp_path)
    spaced = tmp_path / "it's a 'spaced' tree"
    monkeypatch.setattr(run_module, "NEXT", spaced)
    script_obj = run_module.SC.load(script)
    driver = run_module.Driver(script=script_obj, run_dir=tmp_path / "run",
                               claude_bin=str(wrapper))
    built = run_module._resume_line(driver, run_module.Stop("total"))
    argv = shlex.split(built)
    assert argv[0] == "cd" and argv[1] == str(spaced), built
    assert argv[argv.index("--dir") + 1] == str(tmp_path / "run")


def test_cm_a_refusal_out_of_the_loop_writes_the_record(tmp_path, next_tree,
                                                        monkeypatch):
    """WR-18 (WR-C2-5): a refusal raised inside the loop -- here out of the
    commit row's destination check -- is a stop ``terminal`` with the
    record written: main raises nothing, and the resume line stands."""
    from tests.e2e.proofs import driver as driver_module

    script = tmp_path / "mark.toml"
    script.write_text("""
proof = "mark"
recipe = "brownfield"

[caps.w]
usd = { cheap = 1.0, "*" = 2.0 }
minutes = { cheap = 5, "*" = 5 }
tools = "story"

[[phase]]
name = "go"
goal = ["next=human"]
caps = "w"

  [[phase.open]]
  id = "ship"
  act = "commit"
  text = "tally/audit.py=audit"
""", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"

    def refused_destination(destination, where):
        raise driver_module.Refused(f"{where}: the destination is not ours")

    monkeypatch.setattr(driver_module, "check_destination", refused_destination)
    code = run_module.main([str(script), "--dir", str(run_dir), "--claude",
                            str(wrapper), "--claude-home", str(home)])
    assert code == 1
    record = RC.read(run_dir)
    assert record["state"] == "stopped"
    assert record["stop"]["reason"] == "terminal"
    assert "refused" in record["stop"]["detail"], record["stop"]
    assert record["stop"]["resume"].startswith("cd "), record["stop"]
    # the record's own resume line spells the stand-in's flags when run
    assert "--dir" in record["stop"]["resume"]


def test_cm_total_stop_before_the_second_opening_row(tmp_path, next_tree):
    """WR-C1-3, the branch the finding measured: the stop ``total`` lands
    on the resume before an OPENING row's session -- the turn the act
    appended before it keeps its own snapshot n and its expect ``held``,
    and the stop's snapshot is written onto no turn."""
    script = tmp_path / "stop.toml"
    script.write_text(STOP_SCRIPT.replace(
        '  text = "start the project"\n  caps = "w"',
        '  text = "start the project"\n  caps = "w"\n'
        '  [[phase.open]]\n  id = "more"\n  act = "session"\n'
        '  text = "tell me more"\n  caps = "w"'),
        encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    wrapper = _wrapper(tmp_path)
    run_dir = tmp_path / "run"
    more = {"match": "tell me more", "acts": [],
            "result": {"subtype": "success", "is_error": False, "num_turns": 1,
                       "total_cost_usd": 0.01}}
    env = {"PROOF_WORLD": str(_world_file(tmp_path, [START_ENTRY, more])),
           "CLAUDE_CONFIG_DIR": str(home), "PYTHONDONTWRITEBYTECODE": "1"}
    # the first call stops `total` before the second opening row: the
    # 1.2 total affords the first cap (1.0) but not the second's (1.4)
    first = _run(next_tree, [str(script), "--dir", str(run_dir), "--claude",
                             str(wrapper), "--claude-home", str(home),
                             "--total", "1.2"], env)
    record = RC.read(run_dir)
    assert record["stop"]["reason"] == "total", (
        first.stdout + first.stderr + json.dumps(record["stop"]))
    assert [turn["row"] for turn in record["turns"]] == ["start"], record["turns"]
    held = record["turns"][0]
    assert held["expect"] == "held" and held["snapshot"] == 1, held
    # the resume runs the printed remedy with a still-small total and stops
    # `total` again -- before the second opening row's session, on the
    # resume, where the finding measured it
    prefixed = [one for one in first.stderr.splitlines()
                if one.startswith("stop.resume: ")]
    assert prefixed, first.stderr
    line = prefixed[-1][len("stop.resume: "):]
    assert "--total" in line
    standin = f"{line} --total 1.0 --claude {wrapper} --claude-home {home}"
    second = subprocess.run(["sh", "-c", standin], cwd=next_tree,
                            capture_output=True, text=True,
                            env={**os.environ, **env}, timeout=600)
    stored = RC.read(run_dir)
    assert stored["stop"]["reason"] == "total", (
        second.stdout + second.stderr + json.dumps(stored["stop"]))
    assert [turn["row"] for turn in stored["turns"]] == ["start"], stored["turns"]
    assert stored["turns"][0]["snapshot"] == 1, (
        "the first turn keeps its own snapshot n")
    assert stored["turns"][0]["expect"] == "held", (
        "the first turn keeps its own expect")


def test_the_reading_guard_scores_every_shape_of_the_command():
    """widen-proof-drivers-r2-C2-2: the scan is a function of the source,
    so a synthetic file scores it -- six flagless calls, six problems,
    whatever the spelling around the command: a join either side, a
    starred splat, the runner string, the bare name, and a join wrapped
    in ``list()``. Beside the base's shapes the one rule of this pass
    (ORCH-1123's ruling) reads the calls that hand a child an
    environment without ``subprocess``, wherever they stand, and the
    expressions that run nothing -- an assert that compares the runner's
    path, a loop over the words of ``CMD``, a comparison of its first
    word -- score nothing, as on the base."""
    source = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_one():
    argv = ["--dir", "d"]
    subprocess.run(CMD + argv)
    subprocess.run([*CMD, "script", "--dir", "d"])
    subprocess.run(["uv", "run", "--no-sync", "python", "-B",
                    "tests/e2e/proofs/run.py", "x"])
    subprocess.run(CMD)
    subprocess.run(["env", "A=1"] + CMD + ["script", "--dir", "d"])
    subprocess.run(list(CMD) + ["script", "--dir", "d"])
'''
    found = _call_problems(source, "synthetic.py")
    assert len(found) == 6, found
    # every shape falls to the carried-by-shape branch: a ``CMD + argv``
    # whose right side spells no constant is read there too
    assert sum("carries the command" in one for one in found) == 6, found

    # the ruled rule (ORCH-1123) reads every call that hands an
    # environment without subprocess: os.execve, os.execle, os.execlpe
    # and os.posix_spawnp are named wherever they stand
    spawned = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_eight():
    os.execve("/bin/sh", ["sh"], {"PATH": "/bin"})
    os.execle("/bin/sh", "sh", {"PATH": "/bin"})
    os.execlpe("/bin/sh", "sh", {"PATH": "/bin"})
    os.posix_spawnp("/bin/sh", ["sh"], {"PATH": "/bin"})
'''
    spawned_found = _call_problems(spawned, "spawned.py")
    assert len(spawned_found) == 4, spawned_found
    assert all("hands a child" in one for one in spawned_found), spawned_found

    # an os call that itself spells both flags is named by the ruled rule
    # all the same: the environment it hands over is read by no layer of
    # the fixture
    shaded = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_nine():
    os.execve("/usr/bin/env", ["env", *CMD, "x", "--claude", "w",
                               "--claude-home", "h"], {"PATH": "/bin"})
    os.posix_spawn("/usr/bin/env", ["env", *CMD, "x", "--claude", "w",
                                    "--claude-home", "h"], {"PATH": "/bin"})
'''
    shaded_found = _call_problems(shaded, "shaded.py")
    assert len(shaded_found) == 2, shaded_found
    assert all("hands a child" in one for one in shaded_found), shaded_found

    # a call in an assert, a with, an if, a for or a walrus if is walked
    # like any other: six problems, four of the ``CMD + ...`` branch and
    # two carried by shape
    shaped = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_six(tmp_path):
    assert subprocess.run(CMD + ["x", "--dir", "d"]).returncode == 0
    with subprocess.Popen(CMD + ["x", "--dir", "d"]) as handle:
        pass
    if subprocess.run(CMD + ["x", "--dir", "d"]).returncode:
        pass
    for line in subprocess.run(CMD + ["x"], capture_output=True).stdout:
        pass
    assert subprocess.run(["uv", "run", "python",
                           "tests/e2e/proofs/run.py", "x"]).returncode == 0
    if (done := subprocess.run([*CMD, "x"])).returncode:
        pass
'''
    shaped_found = _call_problems(shaped, "shaped.py")
    assert len(shaped_found) == 6, shaped_found
    assert sum("(CMD + ...) names no" in one
               for one in shaped_found) == 4, shaped_found
    assert sum("carries the command" in one
               for one in shaped_found) == 2, shaped_found

    # three expressions that run nothing score nothing, as on the base:
    # an assert that compares the runner's path
    inert_path = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_ten(done):
    assert "tests/e2e/proofs/run.py" in done.stdout
'''
    assert _call_problems(inert_path, "inert.py") == []

    # a loop over the words of CMD
    inert_loop = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_eleven():
    for word in CMD:
        pass
'''
    assert _call_problems(inert_loop, "inert.py") == []

    # a comparison of CMD's first word
    inert_word = '''
CMD = ["uv", "run", "--no-sync", "python", "-B", "tests/e2e/proofs/run.py"]


def test_twelve():
    assert CMD[0] == "uv"
'''
    assert _call_problems(inert_word, "inert.py") == []


def test_the_wrapper_runs_from_a_blank_apostrophe_folder(tmp_path, monkeypatch):
    """ORCH-1124: ``write_wrapper`` quotes the interpreter and the world's
    own path, so the wrapper runs from a folder whose name holds a blank
    and an apostrophe even when the interpreter it execs stands under
    such a folder too -- and the argument the world answers comes back.
    (macOS was not played.)"""
    folder = tmp_path / "a b'c"
    home_of_python = tmp_path / "py tho'n"
    home_of_python.mkdir()
    link = home_of_python / "py tho'n"
    link.symlink_to(Path(sys.executable).resolve())
    monkeypatch.setattr(sys, "executable", str(link))
    wrapper = write_wrapper(folder)
    done = subprocess.run([str(wrapper), "--version"], capture_output=True,
                          text=True, timeout=120,
                          env={"PATH": "/usr/bin:/bin",
                               "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.returncode == 0, done.stdout + done.stderr
    assert "proof-world 2.1.332" in done.stdout, done.stdout + done.stderr


def test_the_fixture_judges_the_path_a_child_is_handed(tmp_path):
    """ORCH-1123, the measure at run time: the fixture's wrapper reads the
    environment each child is handed -- a PATH of the test's own making
    that resolves ``claude`` outside the fixture's stand-ins is recorded,
    and the teardown names the program and the call. The test's own
    stand-in pair stands in a folder beside ``tmp_path`` and is removed
    again; its logs stay empty: the child was a ``sh`` that exits, and
    no ``claude`` was asked."""
    import shutil
    import tempfile

    from tests.unit import proof_drivers_world as world

    judge = world.CHILD_ENVIRONMENT_JUDGES[str(tmp_path)]
    outside = tempfile.mkdtemp(prefix="beside-", dir=tmp_path.parent)
    try:
        logs = world.write_logging_stand_ins(Path(outside), Path(outside))
        subprocess.run(["sh", "-c", "exit 0"], capture_output=True,
                       env={"PATH": f"{outside}{os.pathsep}/usr/bin:/bin"},
                       timeout=60)
        assert sorted(program for program, _call in judge.spoken) == [
            str(Path(outside) / name) for name in ("claude", "claude-code")
        ], judge.spoken
        # the demonstration is the test's own: the teardown of the
        # fixture is not to fail on the call this test asserts on
        judge.spoken.clear()
        for log in logs:
            assert _log_lines(log) == [], _log_lines(log)
    finally:
        shutil.rmtree(outside)


def test_the_teardown_judgement_names_the_program_and_the_call(tmp_path):
    """ORCH-1123, parts 1 and 2, and co-final-product-214-C1-2: the
    teardown's judgment stands in its own function of the world module,
    and its message names the program and the call. The judge here is the
    fixture's own class: a PATH whose ``claude`` answers outside the
    test's temp folder is recorded by ``judge.judge`` -- an environment
    that keeps a live ``PYTEST_CURRENT_TEST`` included (part 2: the
    exemption is gone) -- and named by ``_teardown_problems``; a child
    typed as a shell string is named as the string it is, its characters
    not joined with blanks (C1-2). The stand-ins are the world's own
    refusing pair, never a program of the machine; the folder beside
    ``tmp_path`` is removed again."""
    import shutil
    import tempfile

    from tests.unit import proof_drivers_world as world

    outside = tempfile.mkdtemp(prefix="beside-", dir=tmp_path.parent)
    try:
        logs = world.write_logging_stand_ins(Path(outside), Path(outside))
        judge = world.ChildEnvironmentJudge(tmp_path / "stand-in-path",
                                           tmp_path)
        # an environment that keeps the test variable: judged like any
        # other, against the test's own temp folder (ORCH-1123 part 2)
        judge.judge({"PATH": f"{outside}{os.pathsep}/usr/bin:/bin",
                     "PYTEST_CURRENT_TEST": "tests/unit/x.py::test_y"},
                    ["sh", "-c", "claude --version"])
        assert sorted(program for program, _call in judge.spoken) == [
            str(Path(outside) / name) for name in ("claude", "claude-code")
        ], judge.spoken
        # a shell=True child: its call reads as the sentence it is (C1-2)
        shell_line = ("uv run --no-sync python -B tests/e2e/proofs/run.py x"
                      " --claude w --claude-home h")
        stringy = world.ChildEnvironmentJudge(tmp_path / "stand-in-path",
                                              tmp_path)
        stringy.judge({"PATH": f"{outside}{os.pathsep}/usr/bin:/bin"},
                      shell_line)
        assert stringy.spoken, "the shell string's claude went unrecorded"
        assert all(call == shell_line
                   for _program, call in stringy.spoken), stringy.spoken
        # (R5)(b) of the ruling: the limit for an environment WITHOUT the
        # test variable is the stand-in folder -- a claude inside the
        # test's temp folder but outside it is recorded; the same PATH
        # with a live test variable is not. The table's row
        # ``cmd-limit-boundary-for-every-env`` takes the limit from the
        # boundary for every environment, and the first assertion turns
        # red under it.
        others = tmp_path / "other"
        world.write_logging_stand_ins(others, others)
        limited = world.ChildEnvironmentJudge(tmp_path / "stand-in-path",
                                              tmp_path)
        limited.judge({"PATH": f"{others}{os.pathsep}/usr/bin:/bin"},
                      ["sh", "-c", "claude --version"])
        assert sorted(program for program, _call in limited.spoken) == [
            str(others / name) for name in ("claude", "claude-code")
        ], limited.spoken
        limited_problems = world._teardown_problems([], limited)
        assert any(str(others / "claude") in one
                   for one in limited_problems), limited_problems
        exempt = world.ChildEnvironmentJudge(tmp_path / "stand-in-path",
                                             tmp_path)
        exempt.judge({"PATH": f"{others}{os.pathsep}/usr/bin:/bin",
                      "PYTEST_CURRENT_TEST": "tests/unit/x.py::test_y"},
                     ["sh", "-c", "claude --version"])
        assert exempt.spoken == [], exempt.spoken
        # the teardown names the program and the call (ORCH-1123 part 1)
        problems = world._teardown_problems([], judge)
        assert any(str(Path(outside) / "claude") in one for one in problems), (
            problems)
        assert any("claude --version" in one for one in problems), problems
        for log in logs:
            assert _log_lines(log) == [], _log_lines(log)
    finally:
        shutil.rmtree(outside)


def test_the_fixture_teardown_raises_on_what_was_played(tmp_path):
    """(R5)(a) of the ruling on the unit's report: the fixture's raise is
    held by a test. The fixture's generator is driven in process, on
    folders of its own: a stand-in asked, its finalizer raises and names
    the call; a record of the judge, it raises and names the program and
    the call; neither, it ends clean. The table's row
    ``cmd-teardown-raises-nothing`` lays ``if problems and False:`` over
    the fixture's raise, and this test turns red under it. The stand-ins
    are the world's own refusing pair, never a program of the machine."""
    import shutil
    import tempfile

    from tests.unit import proof_drivers_world as world

    drive = world.claude_stand_ins_on_path.__wrapped__

    # a stand-in asked: the finalizer raises and names the call
    first = drive(tmp_path / "first")
    next(first)
    folder = tmp_path / "first" / "stand-in-path"
    subprocess.run([str(folder / "claude"), "--version"],
                   capture_output=True, timeout=60)
    with pytest.raises(AssertionError) as raised:
        next(first, None)
    assert "the test reached a PATH stand-in" in str(raised.value), (
        raised.value)
    assert "--version" in str(raised.value), raised.value

    # a record of the judge: it raises and names the program and the call
    outside = tempfile.mkdtemp(prefix="beside-", dir=tmp_path.parent)
    try:
        world.write_logging_stand_ins(Path(outside), Path(outside))
        second = drive(tmp_path / "second")
        next(second)
        judge = world.CHILD_ENVIRONMENT_JUDGES[str(tmp_path / "second")]
        judge.judge({"PATH": f"{outside}{os.pathsep}/usr/bin:/bin",
                     "PYTEST_CURRENT_TEST": "tests/unit/x.py::test_y"},
                    ["sh", "-c", "claude --version"])
        with pytest.raises(AssertionError) as raised:
            next(second, None)
        assert "outside its stand-ins" in str(raised.value), raised.value
        assert "claude --version" in str(raised.value), raised.value
    finally:
        shutil.rmtree(outside)

    # neither: it ends clean
    third = drive(tmp_path / "third")
    next(third)
    assert next(third, None) is None


def test_the_judge_reads_what_the_child_will_be_handed(tmp_path, monkeypatch):
    """ORCH-1297: the judge reads what the child will be handed, whatever
    the shape of the handing -- the process's own environment when no
    ``env=`` is handed at all, any mapping (``os.environ``, a mapping
    proxy), the positional eleventh argument, a relative or empty
    ``PATH`` entry against the child's working folder, and an
    ``executable=`` naming the program by its path. The stand-ins are
    the world's own refusing pair in a folder beside ``tmp_path``,
    removed again; nothing outside the temp folder is asked for."""
    import shutil
    import tempfile
    import types

    from tests.unit import proof_drivers_world as world

    outside = tempfile.mkdtemp(prefix="beside-", dir=tmp_path.parent)
    try:
        logs = world.write_logging_stand_ins(Path(outside), Path(outside))
        judge = world.CHILD_ENVIRONMENT_JUDGES[str(tmp_path)]

        def recorded():
            found = sorted(program for program, _call in judge.spoken)
            judge.spoken.clear()
            return found

        besides = [str(Path(outside) / name)
                   for name in ("claude", "claude-code")]

        # a mapping proxy hands the PATH over like a dict does
        judge.judge(types.MappingProxyType(
            {"PATH": f"{outside}{os.pathsep}/usr/bin:/bin"}),
            ["claude", "--version"])
        assert recorded() == besides, judge.spoken

        # the environment handed by position: Popen's eleventh parameter
        child = subprocess.Popen(["sh", "-c", "exit 0"], -1, None, None,
                                 subprocess.DEVNULL, subprocess.DEVNULL,
                                 None, True, False, None,
                                 {"PATH":
                                  f"{outside}{os.pathsep}/usr/bin:/bin",
                                  "PYTEST_CURRENT_TEST":
                                      "tests/unit/x.py::test_y"})
        child.wait(60)
        assert recorded() == besides, judge.spoken

        # a relative and an empty PATH entry: the child's working folder
        judge.judge({"PATH": f"{Path(outside).name}"
                             f"{os.pathsep}/usr/bin:/bin"},
                    ["claude", "--version"], cwd=Path(outside).parent)
        assert recorded() == besides, judge.spoken
        judge.judge({"PATH": f"{os.pathsep}/usr/bin:/bin"},
                    ["claude", "--version"], cwd=outside)
        assert recorded() == besides, judge.spoken

        # executable= names the program by its path: judged on its own,
        # recorded once, whatever the PATH resolves beside it
        judge.judge({"PATH": "/usr/bin:/bin"}, ["x", "--version"],
                    executable=Path(outside) / "claude")
        assert recorded() == [str(Path(outside) / "claude")], judge.spoken

        # no env=: the process's own environment at the call, and the
        # os.environ mapping read like any other
        monkeypatch.setenv("PATH", f"{outside}{os.pathsep}/usr/bin:/bin")
        judge.judge(os.environ, ["claude", "--version"])
        assert recorded() == besides, judge.spoken
        judge.judge(None, ["claude", "--version"])
        assert recorded() == besides, judge.spoken

        for log in logs:
            assert _log_lines(log) == [], _log_lines(log)
    finally:
        shutil.rmtree(outside)


def test_the_wrapper_hands_the_judge_what_the_child_runs(tmp_path):
    """ORCH-1297, part 2: the shapes go through a real ``subprocess.run``
    under the fixture's own judge, so what is measured is the wrapper's
    forwarding of ``cwd=`` and ``executable=`` -- dropping either from
    the judge call leaves the case unrecorded (the table's
    cmd-judge-cwd-not-handed-to-the-judge and
    cmd-judge-executable-not-handed-to-the-judge), and reading the
    executable as the PATH loop's fallback or without its name rule
    turns the record and the spared call red. Each child is
    ``sh -c 'exit 0'``; the refusing stand-ins stand in a folder beside
    ``tmp_path`` and log the moment a child reaches one."""
    import shutil
    import tempfile

    from tests.unit import proof_drivers_world as world

    outside = tempfile.mkdtemp(prefix="beside-", dir=tmp_path.parent)
    try:
        logs = world.write_logging_stand_ins(Path(outside), Path(outside))
        judge = world.CHILD_ENVIRONMENT_JUDGES[str(tmp_path)]
        beside = str(Path(outside) / "claude")
        besides = sorted([beside,
                          str(Path(outside) / "claude-code")])

        def recorded():
            found = sorted(program for program, _call in judge.spoken)
            judge.spoken.clear()
            return found

        # executable= names the program by its path and no env= is
        # handed: the child is the beside stand-in, asked once, recorded
        done = subprocess.run(["sh", "-c", "exit 0"], executable=beside,
                              capture_output=True)
        assert done.returncode == 1, done
        assert recorded() == [beside], judge.spoken
        assert len(_log_lines(logs[0])) == 1, _log_lines(logs[0])

        # a relative PATH entry against the cwd= of the call
        done = subprocess.run(
            ["sh", "-c", "exit 0"],
            env={"PATH": f"{Path(outside).name}{os.pathsep}/usr/bin:/bin"},
            cwd=Path(outside).parent, capture_output=True)
        assert done.returncode == 0, done
        assert recorded() == besides, judge.spoken

        # an empty PATH entry: the working folder holds the stand-ins
        done = subprocess.run(["sh", "-c", "exit 0"],
                              env={"PATH": f"{os.pathsep}/usr/bin:/bin"},
                              cwd=outside, capture_output=True)
        assert done.returncode == 0, done
        assert recorded() == besides, judge.spoken

        # an executable= that names no claude is not recorded (C1-1: the
        # name rule), and the child runs
        done = subprocess.run(["sh", "-c", "exit 0"], executable="/bin/sh",
                              env={"PATH": "/usr/bin:/bin"},
                              capture_output=True)
        assert done.returncode == 0, done
        assert recorded() == [], judge.spoken

        # a bytes cwd is decoded, the child still runs (rc 0, C1-1)
        held = tmp_path / "held"
        held.mkdir()
        done = subprocess.run(
            ["sh", "-c", "exit 0"],
            env={"PATH": f"noclausehere{os.pathsep}/usr/bin:/bin"},
            cwd=os.fsencode(held), capture_output=True)
        assert done.returncode == 0, done
        assert recorded() == [], judge.spoken

        # the process's working folder removed under the call: no entry
        # needs it, nothing raises, the child runs; a relative entry
        # under the same call stands unresolved instead of raising
        gone = tmp_path / "gone"
        gone.mkdir()
        keeper = os.getcwd()
        os.chdir(gone)
        try:
            gone.rmdir()
            done = subprocess.run(["sh", "-c", "exit 0"],
                                  env={"PATH": "/usr/bin:/bin"},
                                  capture_output=True)
            assert done.returncode == 0, done
            done = subprocess.run(
                ["sh", "-c", "exit 0"],
                env={"PATH": f"noclausehere{os.pathsep}/usr/bin:/bin"},
                capture_output=True)
            assert done.returncode == 0, done
        finally:
            os.chdir(keeper)
        assert recorded() == [], judge.spoken
        assert len(_log_lines(logs[0])) == 1, _log_lines(logs[0])
        assert _log_lines(logs[1]) == [], _log_lines(logs[1])
    finally:
        shutil.rmtree(outside)


def test_the_reading_guard_flags_the_calls_no_wrapper_starts():
    """ORCH-1297: the guard's scan names the spellings whose child the
    ``Popen`` wrapper does not start -- ``os.system``, ``os.popen`` and
    ``pty.spawn`` beside the exec, spawn and posix_spawn spellings --
    and its words hold for the bare ``os.spawn*`` spellings too, whose
    child takes the process's own environment. ``os.popen`` carries its
    own message: the child it starts is a real ``subprocess.Popen`` the
    judge reads as the process's own environment (C1-2)."""
    source = '''
def test_one():
    os.system("claude --version")
    os.popen("claude --version")
    pty.spawn(["claude", "--version"])
    os.spawnv(os.P_NOWAIT, "/bin/sh", ["sh"])
    os.spawnve(os.P_WAIT, "/bin/sh", ["sh"], {"PATH": "/bin"})
'''
    found = _call_problems(source, "beside.py")
    assert len(found) == 5, found
    assert sum("hands a child" in one for one in found) == 4, found
    assert sum("the process's own" in one for one in found) == 4, found
    assert sum("does not read" in one for one in found) == 1, found
    popen = [one for one in found
             if "os.popen() starts a subprocess.Popen" in one]
    assert len(popen) == 1, found
    assert "which the judge reads as the process's own environment" \
        in popen[0], popen
    assert "the PATH its shell line sets is read by no layer" \
        in popen[0], popen



def test_the_wrapper_quotes_the_worlds_own_path(tmp_path, monkeypatch):
    """ORCH-1124, the second half: the world's own path stands quoted in
    the wrapper as the interpreter does -- ``shlex.split`` reads the exec
    line as one word for the interpreter and one for the world file, also
    when the world's path holds a blank and an apostrophe. The line is
    read, not played: the world file stands nowhere. (macOS was not
    played.)"""
    import shlex

    world_file = tmp_path / "w o'rld" / "proof_drivers_world.py"
    monkeypatch.setattr(proof_drivers_world, "__file__", str(world_file))
    wrapper = write_wrapper(tmp_path / "bin")
    line = wrapper.read_text(encoding="utf-8").splitlines()[1]
    words = shlex.split(line)
    assert words[0] == "exec", line
    assert sys.executable in words, line
    assert str(world_file) in words, line


def test_the_stand_in_log_path_is_quoted(tmp_path):
    """co-final-product-160-C1-1: the stand-ins write their log's path
    quoted, so a folder whose name holds a space and an apostrophe
    gathers its own calls -- and nothing spills beside the folder."""
    folder = tmp_path / "a b'c"
    logs = write_logging_stand_ins(folder, folder)
    for name in ("claude", "claude-code"):
        subprocess.run([str(folder / name), "--version"], capture_output=True,
                       text=True, timeout=60)
    for log in logs:
        # co-final-product-160-C2-3: the log stands in the folder it was
        # given, not one folder up under the same name
        assert log.parent == folder, f"the log left its folder: {log}"
        assert log.is_file(), f"the stand-in spilled its call: {log}"
        assert log.read_text(encoding="utf-8").strip() == "--version", \
            log.read_text(encoding="utf-8")
    known = {"a b'c", "stand-in-path"}
    strangers = [p for p in tmp_path.iterdir() if p.name not in known]
    assert [p.name for p in strangers] == [], (
        f"the stand-ins wrote beside their folder: {strangers}")


def test_the_refusing_path_logs_where_it_says(tmp_path):
    """co-final-product-160-C2-1: the refusing stand-ins of
    ``_refusing_path`` write their log's path quoted whole, so a folder
    whose name holds every character a shell reads in a word (a blank,
    a tab, a newline, both quotes, a dollar sign, a backquote, a
    backslash before a dollar sign, and ; & | < > ( ) * ? [ ] # ~ ! { }
    ^) gathers its own calls, and nothing spills beside the folder. The
    table's three rows of this test (the path bare; the path in double
    quotes with each dollar sign escaped; an escaper that knows six
    characters and leaves the rest bare) each leave these logs empty:
    under each, a temp folder named with a character that quoting
    leaves to the shell makes the empty logs a test of the refusal
    holds against a dropped refusal no measure. The name ends with a
    euro sign and the character 0x7f, and its braces read {x,y}
    (co-final-product-160-IC-1: a quoting that folds the name to ASCII
    or drops its unprintable characters drops the stand-ins' calls;
    brace expansion under bash as /bin/sh is not measured -- macOS was
    not played)."""
    odd = ("a b'c$d\"e`f\\$g\nh\ti;j&k|l<m>n(o)p*q?r[s]t#u~v!w{x,y}y^z"
           "\u20ac\x7f")
    root = tmp_path / odd
    root.mkdir()
    folder, logs = _refusing_path(root)
    for name in ("claude", "claude-code"):
        subprocess.run([str(folder / name), "--version"], capture_output=True,
                       text=True, timeout=60, cwd=tmp_path)
    for log in logs:
        assert log.parent == root, f"the log left its folder: {log}"
        assert _log_lines(log) == ["--version"], (str(log), _log_lines(log))
    assert sorted(p.name for p in root.iterdir()) == [
        "refusing-path", "refusing-path-claude-code.log",
        "refusing-path-claude.log"], sorted(p.name for p in root.iterdir())
    known = {odd, "stand-in-path"}
    strangers = [p.name for p in tmp_path.iterdir() if p.name not in known]
    assert strangers == [], (
        f"the stand-ins wrote beside their folder: {strangers}")


def test_the_world_script_pays_no_pytest_import(tmp_path):
    """co-final-product-160-C1-4: the world file is the tests' ``--claude``
    program -- write_wrapper execs it once per session turn of every test
    that plays the command -- so its pytest import and the autouse fixture
    stand behind the ``__name__`` gate: with ``-X importtime`` no import
    line of a turn's stderr names pytest."""
    done = subprocess.run(
        [sys.executable, "-B", "-X", "importtime",
         str(Path(proof_drivers_world.__file__).resolve()),
         "-p", "setup the project", "--output-format", "json"],
        capture_output=True, text=True, timeout=120,
        env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"})
    imports = [line for line in done.stderr.splitlines()
               if line.startswith("import time:")]
    assert imports, done.stderr
    names = [line.rsplit("| ", 1)[-1].strip() for line in imports]
    assert not any(one == "pytest" for one in names), done.stderr[-2000:]
