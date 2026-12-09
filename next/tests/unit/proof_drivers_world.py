#!/usr/bin/env python3
"""The proof tests' ``--claude`` binary: the scripted platform (RD 3.2, the
stand-in; plan proof-drivers.md 2, ``W``).

Behind a ``sh`` wrapper -- ``exec <python> -B <W> "$@"`` -- it answers the
command line ``PB.run_attempt`` builds: it takes the first unused entry of
``$PROOF_WORLD`` whose ``match`` begins its ``-p`` prompt, plays the entry's
acts through real code, and prints its ``result`` as ``--output-format
json`` does. An entry an invocation played is marked taken in the file, so
the next session takes the next entry.

    {"match": "Setup the project,", "acts": [...], "result": {...},
     "exit_code": 0}

Acts, each played in order:

- ``{"init": [argv...]}`` -- the plugin copy's real ``vsdd init``, the
  arguments as given;
- ``{"open": {"kind": ..., "cycle": ..., "packet": ...}}`` -- the decision
  is opened and approved as ``LD.make_ready`` approves one;
- ``{"expand": {"prompt": "/vsdd-factory:decide ...", ...}}`` -- the prompt
  as ``payload("UserPromptExpansion/decide", ...)`` through
  ``tests.hooks.runner_helpers.run_hook``: the real ``decisions`` rule,
  whose refusal is the entry's result;
- ``{"evidence": {...record...}}`` -- one evidence record through the real
  store; ``{"drop": "<relative path>"}`` -- one file under
  ``.factory/local`` gone;
- ``{"step": {...}}`` -- a step record under ``local/runs/`` through the
  real store, its verdict the marker writer's (the shipped verdict
  ``tests/unit/caller_markers`` builds);
- ``{"pull": {...}}`` -- one pull request in the ``gh`` double's state,
  which the run's ``control.seed`` prepared;
- ``{"world": {...plan...}}`` -- a shipped or an improvised launch, through
  ``tests.unit.fixtures.e2e.fake_claude.write_fake_world``, whose records
  have the shipped shape;
- ``{"await": "<path>"}`` -- until the path exists;
- ``{"sleep": seconds}`` -- as the name says;
- ``{"exit": code}`` -- the process exits with the code after its acts.

Without ``$PROOF_WORLD`` it answers ``error_no_world`` as the origin world
does. It refuses the real ``~/.claude`` when it would write there.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shlex
import sys
import time
from pathlib import Path

PROOFS = Path(__file__).resolve().parent
E2E = PROOFS.parent
NEXT = E2E.parent

if __package__ in (None, ""):
    sys.path.insert(0, str(NEXT / "plugins" / "vsdd-factory" / "py"))
    sys.path.insert(0, str(NEXT))

_NO_RESULT = {"subtype": "error_no_world", "is_error": True, "num_turns": 0}


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--version" in argv:
        print("proof-world 2.1.332 (the proof tests' scripted platform)")
        return 0
    known = _parse(argv)
    world_path = os.environ.get("PROOF_WORLD", "")
    if not world_path or not Path(world_path).is_file():
        print(json.dumps(_NO_RESULT))
        return 1
    entries, taken = _world(Path(world_path))
    prompt = known.prompt or ""
    index = next(
        (i for i, entry in enumerate(entries)
         if i not in taken and prompt.startswith(str(entry.get("match", "")))),
        None,
    )
    if index is None:
        print(json.dumps({"subtype": "error_no_entry", "is_error": True, "num_turns": 0,
                          "result": f"no entry matches {prompt[:40]!r}"}))
        return 1
    taken.append(index)
    _save(Path(world_path), entries, taken)
    entry = entries[index]
    result = dict(entry.get("result") or {})
    session_id = str(result.get("session_id") or f"pw-{secrets.token_hex(4)}")
    result.setdefault("session_id", session_id)
    result.setdefault("subtype", "success")
    result.setdefault("is_error", False)
    result.setdefault("num_turns", 1)
    result.setdefault("total_cost_usd", 0.05)
    try:
        for act in entry.get("acts") or []:
            if isinstance(act, dict) and "exit" in act:
                print(json.dumps(result))
                return int(act["exit"])
            _play(act, known, result)
    except Exception as exc:
        result = {"subtype": "error_act", "is_error": True, "num_turns": 0,
                  "session_id": session_id, "result": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(result))
        return 3
    print(json.dumps(result))
    return int(entry.get("exit_code") or 0)


def _parse(argv: list[str]):
    parser = argparse.ArgumentParser(prog="proof_drivers_world")
    parser.add_argument("-p", "--prompt", dest="prompt", default="")
    parser.add_argument("--plugin-dir", dest="plugin_dir", default="")
    for flag in ("--output-format", "--model", "--effort", "--max-budget-usd",
                 "--permission-mode", "--settings", "--setting-sources",
                 "--allowedTools", "--resume"):
        parser.add_argument(flag, default="")
    parser.add_argument("--strict-mcp-config", action="store_true")
    known, _rest = parser.parse_known_args(argv)
    return known


def _world(path: Path) -> tuple[list, list]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data, []
    return list(data.get("entries") or []), list(data.get("taken") or [])


def _save(path: Path, entries: list, taken: list) -> None:
    path.write_text(json.dumps({"entries": entries, "taken": taken}, indent=2),
                    encoding="utf-8")


# --------------------------------------------------------------------------
# The acts


def _play(act: dict, known, result: dict) -> None:
    if not isinstance(act, dict) or len(act) != 1:
        raise ValueError(f"an act is one pair, not {act!r}")
    name, value = next(iter(act.items()))
    home = _home()
    if name == "init":
        _init(value)
    elif name == "open":
        _open(value)
    elif name == "expand":
        _expand(value, result, known)
    elif name == "evidence":
        _evidence(value)
    elif name == "drop":
        _drop(value)
    elif name == "step":
        _step(value)
    elif name == "pull":
        _pull(value)
    elif name == "world":
        _world_act(value, known, home, result)
    elif name == "await":
        _await(value)
    elif name == "sleep":
        time.sleep(float(value))
    else:
        raise ValueError(f"unknown act {name!r}")


def _home() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR", str(Path.home() / ".claude")))


def _cwd() -> Path:
    return Path.cwd()


def _plugin(known) -> Path:
    return Path(known.plugin_dir or "plugins/vsdd-factory")


def _init(value) -> None:
    argv = [str(word) for word in (value if isinstance(value, list) else [])]
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(_cwd()), "init", *argv],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ={"HOME": str(_home())})
    if code != 0:
        raise ValueError(f"vsdd init exited {code}: {err.getvalue().strip()}")


def _open(value) -> None:
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.store import now

    kind = str((value or {}).get("kind") or "brief")
    cycle = str((value or {}).get("cycle") or "c-1")
    packet = str((value or {}).get("packet") or f"# {kind.capitalize()} approved")
    session = str((value or {}).get("session") or f"world-{secrets.token_hex(3)}")
    if cycle_read(_cwd(), cycle) is None:
        # the cycle the decision belongs to, as the loader's recipe writes it
        cycle_write(_cwd(), {
            "id": cycle, "kind": "product", "title": "The proof's cycle",
            "route": "standard", "opened": now(), "baseline": "", "request": "brief",
        })
    decision_open(_cwd(), cycle=cycle, kind=kind, packet=packet)
    if not (value or {}).get("settle", True):
        return  # the decision stands open for the driver's reply to settle
    settle_decision(_cwd(), kind, "approve", [], "", session)


def _expand(value, result: dict, known=None) -> None:
    from tests.hooks.runner_helpers import run_hook

    given = dict(value or {})
    args = str(given.get("args") or "").strip()
    if not args and known is not None:
        # what the driver typed: `/vsdd-factory:decide <id> <words>` -- the
        # act plays the prompt, whose refusal is the entry's result (RD 3.2)
        prompt = str(getattr(known, "prompt", "") or "").strip()
        for word in ("/vsdd-factory:decide", "/decide"):
            if prompt.startswith(word):
                args = prompt[len(word):].strip()
                break
    command = str(given.get("command") or "vsdd-factory:decide")
    hook_payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": str(given.get("session_id") or result.get("session_id") or "pw"),
        "cwd": str(_cwd()),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": command,
        "command_args": args,
        "prompt": f"/{command} {args}".strip(),
    }
    code, out, err = run_hook(hook_payload, "gate", env=_hook_env())
    result["expansion_exit"] = code
    result["expansion"] = {"code": code, "out": out[-500:], "err": err[-500:]}
    if code != 0:
        # The rule's refusal is the entry's result: the turn answers in error.
        result["is_error"] = True
        result["subtype"] = "refused"
        result["result"] = err.strip() or out.strip()


def _hook_env() -> dict:
    """The hook call's environment: the runner runs only inside a factory
    project (`_root_usable`), so the root the run drives is named here --
    without it the call is inert and answers 0 having done nothing."""
    environment = {
        "HOME": os.environ.get("HOME", ""),
        "PYTHONDONTWRITEBYTECODE": "1",
        "VSDD_FACTORY_ROOT": str(_cwd()),
    }
    return environment


def _evidence(value) -> None:
    from vsdd.state.gate_evidence import evidence_write

    record = dict(value or {})
    record.setdefault("gate", "red")
    record.setdefault("subject", "S-9.01")
    record.setdefault("sha", secrets.token_hex(20))
    record.setdefault("passed", True)
    record.setdefault("tests", ["tests/test_stats.py::test_one"])
    record.setdefault("frozen", [])
    record.setdefault("criteria", {})
    evidence_write(_cwd(), record)


def _drop(value) -> None:
    victim = _cwd() / str(value)
    if victim.is_dir():
        import shutil

        shutil.rmtree(victim)
    elif victim.exists():
        victim.unlink()


def _step(value) -> None:
    from tests.unit.caller_markers import shipped
    from vsdd.state import steps as step_store

    fields = dict(value or {})
    result = {
        "run_id": str(fields.get("run_id") or "wf_world"),
        "workflow": str(fields.get("workflow") or "story"),
        "subject": str(fields.get("subject") or "S-9.01"),
        "name": str(fields.get("name") or "review"),
        "attempt": int(fields.get("attempt") or 1),
        "status": str(fields.get("status") or "done"),
    }
    head = str(fields.get("head") or "")
    step_store.store_step(_cwd(), result, str(fields.get("agent_type") or "clerk"),
                          head, agent_id=str(fields.get("agent_id") or ""),
                          origin=shipped())


def _pull(value) -> None:
    from tests.doubles.gh import gh_double

    directory = os.environ.get("GH_DOUBLE_STATE", "")
    if not directory:
        raise ValueError("the act pull needs GH_DOUBLE_STATE in the environment")
    state_path = Path(directory)
    state = gh_double.read_state(state_path)
    number = int(state.get("next_number") or 1)
    fields = dict(value or {})
    title = str(fields.pop("title", "the proof's pull request"))

    def create(record: dict) -> dict:
        pulls = list(record.get("pulls") or [])
        pulls.append({"number": number, "state": "OPEN", "title": title, **fields})
        record["pulls"] = pulls
        record["next_number"] = number + 1
        return record

    gh_double.update_state(state_path, create)


def _world_act(value, known, home: Path, result: dict | None = None) -> None:
    from tests.unit.fixtures.e2e.fake_claude import write_fake_world

    plan = dict(value or {})
    # The records carry the session id the result announces (WR-9): a
    # shipped launch's verdict is read from the session's own records, and
    # another id reads `no_record`.
    if result and result.get("session_id"):
        plan.setdefault("session_id", str(result["session_id"]))
    capture = os.environ.get("VSDD_FACTORY_HOOKS_CAPTURE", "")
    write_fake_world(
        home=home,
        project=_cwd(),
        capture=Path(capture) if capture else home / "capture-unused",
        plan=plan,
        plugin_dir=Path(known.plugin_dir) if known.plugin_dir else None,
    )


def _await(value) -> None:
    path = Path(str(value))
    limit = 30.0
    waited = 0.0
    while not path.exists() and waited < limit:
        time.sleep(0.2)
        waited += 0.2
    if not path.exists():
        raise ValueError(f"the awaited path never appeared: {path}")


def write_wrapper(directory: Path) -> Path:
    """The ``sh`` wrapper a test passes as ``--claude``: it execs this world
    with the interpreter and ``-B``, so no ``__pycache__`` appears under the
    plugin copy however the suite was started. The interpreter and this
    file's own path stand quoted (ORCH-1124): a checkout whose path holds
    a blank cannot split the wrapper's one exec line."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    wrapper = directory / "proof-world.sh"
    wrapper.write_text(
        "#!/bin/sh\n"
        f"exec {shlex.quote(sys.executable)} -B "
        f"{shlex.quote(str(Path(__file__).resolve()))} \"$@\"\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return wrapper


def _logged_calls(log: Path) -> list[str]:
    """The calls a stand-in recorded: none, when nothing reached for it."""
    if not log.is_file():
        return []
    return [line for line in log.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def write_logging_stand_ins(folder: Path, log_dir: Path) -> list[Path]:
    """The two logging stand-ins the autouse fixture installs: ``claude``
    and ``claude-code`` written into ``folder``, each recording its
    arguments in its own log under ``log_dir``, answering a version under
    the roster's floor and failing. The log's path stands quoted in the
    script (co-final-product-160-C1-1): a folder whose name holds a space
    gathers its own calls and spills nothing beside it."""
    folder.mkdir(parents=True, exist_ok=True)
    logs: list[Path] = []
    for name in ("claude", "claude-code"):
        log = log_dir / f"stand-in-path-{name}.log"
        binary = folder / name
        binary.write_text(
            "#!/bin/sh\n"
            f"printf '%s\\n' \"$*\" >> {shlex.quote(str(log))}\n"
            "echo 'claude 1.0.0 (a refusing stand-in)'\n"
            "exit 1\n",
            encoding="utf-8",
        )
        binary.chmod(0o755)
        logs.append(log)
    return logs


# co-final-product-160-C1-4: this module is also the tests' --claude
# program -- write_wrapper execs it once per session turn of every test
# that plays the command -- and a turn pays no pytest import: the import
# and the autouse fixture stand behind this gate.
if __name__ != "__main__":
    import pytest
    import subprocess
    from collections.abc import Mapping

    #: ORCH-1123: the judge of the environments a test hands to its
    #: children, keyed by the test's own temp folder, so the test that
    #: asserts on its judge can find it.
    CHILD_ENVIRONMENT_JUDGES: dict = {}

    class ChildEnvironmentJudge:
        """ORCH-1123, the measure at run time: a wrapper around
        ``subprocess.Popen`` the fixture installs for the length of each
        test and takes off at its teardown, a failing test's too. Every
        environment handed to ``subprocess.Popen`` is read, whatever
        ``PYTEST_CURRENT_TEST`` holds in it -- a ``dict``, any other
        mapping, the positional eleventh argument, and the process's own
        environment when the call hands no ``env=`` at all: where it
        names a ``PATH`` on which ``claude`` or ``claude-code`` resolves
        to a program outside the limit, the program and the call are
        recorded, and the test fails at teardown naming both. A relative
        or empty ``PATH`` entry is resolved against the child's working
        folder -- the ``cwd=`` the call hands over, the process's own
        when it hands none -- asked for only when such an entry needs
        it, the entries left unresolved where the working folder cannot
        be read. An ``executable=`` is judged on its own, never as the
        PATH resolution's fallback, where the environment read names a
        ``PATH`` that is not empty: with ``shell=False`` it is what
        runs -- a name with a folder part against the child's working
        folder, a bare name over the same ``PATH`` folders -- recorded
        once when its name, as given or of the file it resolves to, is
        ``claude`` or ``claude-code`` and it stands outside the limit;
        with ``shell=True`` it is the shell that runs the line, and it
        is not judged. The
        limit is the test's own temp folder for an environment that keeps
        a live ``PYTEST_CURRENT_TEST``, and the fixture's stand-in folder
        for one that does not. A PATH on which neither name resolves, or
        whose first resolution stands under the limit, is held. What no
        layer reads is the ``PATH`` a child resolves inside a shell line
        or through the ``env`` program, and the environment of a child of
        a child: ``os.system`` and ``pty.spawn`` start no
        ``subprocess.Popen``, ``os.popen`` starts one with no ``env=``
        (read here as the process's own at the call), and an
        ``os.exec*``/``os.spawn*`` call hands its environment over beside
        the wrapper. Nor is read: an ``executable=`` under ``shell=True``
        or beside an environment that names no ``PATH`` or an empty one;
        a first word that names its program with a folder part; a
        ``PATH`` under a bytes key; and a ``subprocess.Popen`` a module
        took hold of before the fixture installed the wrapper."""

        def __init__(self, home: Path, boundary: Path):
            self.home = Path(home)
            self.boundary = Path(boundary)
            self.spoken: list[tuple[str, str]] = []
            self._original = None

        def install(self) -> None:
            judge, original = self, subprocess.Popen
            self._original = original

            class _Watched(original):
                def __init__(self, args, bufsize=-1, executable=None,
                             stdin=None, stdout=None, stderr=None,
                             preexec_fn=None, close_fds=True, shell=False,
                             cwd=None, env=None, universal_newlines=None,
                             startupinfo=None, creationflags=0,
                             restore_signals=True, start_new_session=False,
                             pass_fds=(), **kwargs):
                    judge.judge(env, args, executable=executable, cwd=cwd,
                                shell=shell)
                    super().__init__(args, bufsize, executable, stdin, stdout,
                                     stderr, preexec_fn, close_fds, shell,
                                     cwd, env, universal_newlines,
                                     startupinfo, creationflags,
                                     restore_signals, start_new_session,
                                     pass_fds, **kwargs)

            subprocess.Popen = _Watched

        def remove(self) -> None:
            if self._original is not None:
                subprocess.Popen = self._original
                self._original = None

        def judge(self, env, args, executable=None, cwd=None,
                  shell=False) -> None:
            if env is None:
                # ORCH-1297: a child handed no env= takes the process's
                # own environment as it stands at the call
                env = os.environ
            if not isinstance(env, Mapping):
                return
            path = env.get("PATH")
            if not path:
                return
            # ORCH-1123, the second look: a dict handed as env= is read,
            # the test variable's live or not; one that keeps a live
            # PYTEST_CURRENT_TEST is judged against the test's own temp
            # folder, one without it against the stand-in folder.
            limit = self.boundary if env.get("PYTEST_CURRENT_TEST") \
                else self.home
            limit = limit.resolve()
            # ORCH-1297: a relative or empty PATH entry resolves against
            # the child's working folder -- the cwd= the call hands over,
            # the process's own when it hands none. The folder is asked
            # for only when such an entry needs it, and where it cannot
            # be read -- the working folder removed under the call --
            # those entries stand unresolved instead of raising.
            asked: list = []

            def working():
                if not asked:
                    try:
                        asked.append(Path(os.fsdecode(cwd))
                                     if cwd is not None else Path.cwd())
                    except OSError:
                        asked.append(None)
                return asked[0]

            folders = []
            for entry in str(path).split(os.pathsep):
                if not entry:
                    base = working()
                    if base is not None:
                        folders.append(base)
                elif os.path.isabs(entry):
                    folders.append(Path(entry))
                else:
                    base = working()
                    if base is not None:
                        folders.append(base / entry)
            for name in ("claude", "claude-code"):
                found = None
                for folder in folders:
                    probe = folder / name
                    if probe.is_file() and os.access(probe, os.X_OK):
                        found = str(probe)
                        break
                if found and limit not in Path(found).resolve().parents:
                    # co-final-product-214-C1-2: a shell=True child's args
                    # are one string -- named as the string it is, its
                    # characters not joined with blanks
                    if isinstance(args, (str, bytes, os.PathLike)):
                        named = str(args)
                    else:
                        named = " ".join(str(word) for word in args)
                    self.spoken.append((found, named))
            # ORCH-1297: executable= is judged on its own, never as the
            # PATH loop's fallback: with shell=False it is what runs,
            # wherever the PATH resolves. A name with a folder part is
            # resolved against the child's working folder, a bare name
            # over the same PATH folders the loop read; it is recorded
            # once when its name -- as given, or of the file it resolves
            # to -- is claude or claude-code and it stands outside the
            # limit. With shell=True it is the shell that runs the line:
            # not judged here. Nor is it reached where the environment
            # names no PATH or an empty one (the return above).
            if executable is None or shell:
                return
            named = os.fsdecode(executable)
            picked = None
            if os.path.dirname(named):
                base = named if os.path.isabs(named) else None
                if base is None:
                    hold = working()
                    if hold is not None:
                        base = str(Path(hold) / named)
                if base is not None:
                    probe = Path(base)
                    if probe.is_file() and os.access(probe, os.X_OK):
                        picked = probe
            else:
                for folder in folders:
                    probe = folder / named
                    if probe.is_file() and os.access(probe, os.X_OK):
                        picked = probe
                        break
            if picked is None:
                return
            resolved = picked.resolve()
            if Path(named).name not in ("claude", "claude-code") \
                    and resolved.name not in ("claude", "claude-code"):
                return
            if limit in resolved.parents:
                return
            if isinstance(args, (str, bytes, os.PathLike)):
                self.spoken.append((str(picked), str(args)))
            else:
                self.spoken.append((str(picked),
                                    " ".join(str(word) for word in args)))

    def _teardown_problems(logs, judge) -> list[str]:
        """The fixture's teardown judgment (ORCH-1123, part 1): the calls
        the PATH stand-ins recorded and the environments a child was
        handed whose ``claude`` answered outside, in one list of messages
        -- empty when the test stayed inside its stand-ins. Every message
        names the program and the call."""
        spoken = [line for log in logs for line in _logged_calls(log)]
        outside = [f"the test handed a child a PATH that answers "
                   f"{program} outside its stand-ins: {call}"
                   for program, call in judge.spoken]
        if spoken or outside:
            return ([f"the test reached a PATH stand-in: {line}"
                     for line in spoken] + outside)
        return []

    @pytest.fixture(autouse=True)
    def claude_stand_ins_on_path(tmp_path):
        """widen-proof-drivers-r2-C2-2: the guarantee measured, not spelled.
        Every test of the proof-driver files runs with a folder first on
        ``os.environ['PATH']`` whose ``claude`` and ``claude-code`` stand-ins
        record every call they are asked for and refuse -- they answer a
        version under the roster's floor, so a run that reaches one reads the
        product's own refusal. At teardown the test fails when a stand-in was
        asked for anything, whatever the spelling of the call that reached for
        it: a test that names its ``--claude`` never consults the folder, and
        a test that hands the PATH to its own refusing folder holds it first.
        ORCH-1123 adds the measure at run time: every environment handed
        to ``subprocess.Popen`` is read by the judge below -- a dict, any
        other mapping, the positional eleventh argument, the process's own
        when the call hands no ``env=`` at all, a relative or empty
        ``PATH`` entry against the child's working folder, and, beside a
        ``PATH`` that is not empty, an ``executable=`` that names what
        runs under ``shell=False`` -- and a handed PATH
        whose ``claude`` answers from outside -- the test's own temp folder
        when the child keeps the test variable, the stand-in folder when it
        does not -- fails the test at teardown naming the program and the
        call, through ``_teardown_problems`` above. What no layer reads
        stands in the judge's own docstring. The reading guard
        of ``test_proof_drivers_cmd.py`` stays the second layer. The files
        pull this fixture in by import, one line each -- a conftest is not
        theirs to hold."""
        folder = tmp_path / "stand-in-path"
        logs = write_logging_stand_ins(folder, tmp_path)
        judge = ChildEnvironmentJudge(folder, tmp_path)
        judge.install()
        CHILD_ENVIRONMENT_JUDGES[str(tmp_path)] = judge
        keeper = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{folder}{os.pathsep}{keeper}"
        try:
            yield logs
        finally:
            judge.remove()
            CHILD_ENVIRONMENT_JUDGES.pop(str(tmp_path), None)
            os.environ["PATH"] = keeper
            problems = _teardown_problems(logs, judge)
            if problems:
                raise AssertionError("; ".join(problems))


if __name__ == "__main__":
    code = main()
    sys.exit(code)
