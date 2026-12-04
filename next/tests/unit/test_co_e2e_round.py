"""The close-out batch co-e2e: the proof of ORCH-108 (no session a driver
starts reaches a real ``gh`` -- no credentials, the double whatever the
shell's start files do, and a leg that fails by name when the delivery's
calls did not reach the double), the two untrue texts of a late kill
(ORCH-65) and the three of the holdout check (WR-e2e-story-C1-1,
widen-e2e-story-r3-C1-2, widen-e2e-story-r3-C2-1).

The proof is built without a session and without the real ``gh``: every
``gh`` of these tests is resolved before it is named, is the tree's double
or a stand-in of the test's own scratch, and the person's machine answers
for nothing (the caller's ``HOME``, ``ZDOTDIR`` and ``BASH_ENV`` are
temporary here; the four token variables are set by the test itself, to
the word ``dummy``, and no token's value is ever read).
"""

from __future__ import annotations

import dataclasses
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.e2e import kills, legs
from tests.e2e.probe import _environment, run_checks
from tests.e2e.shells import DOUBLE_DIR, GH_VARIABLES
from tests.unit.test_e2e_story_legs import (_copy_run, _hook_case,
                                            _judged_by_every_walled_type,
                                            _scripted)

SESSION = "fake-session-1"  # the scripted run's own session
DOUBLE_GH = str(DOUBLE_DIR / "gh")

#: The shells of the proof, each run with its argument and one command: a
#: shell that is not installed is skipped by name, and the proof fails when
#: neither zsh nor bash ran (zsh is absent on some runners).
SHELLS = (("zsh", "-lc"), ("zsh", "-lic"), ("zsh", "-ic"),
          ("bash", "-lc"), ("bash", "-c"), ("bash", "-lic"), ("bash", "-ic"))

#: The start files of the proof's scratch home, each putting the
#: scratch `brew` first, the way Homebrew's line stands in a person's
#: start files. The zsh four are all the files the run's `ZDOTDIR`
#: shadows: a person's `.zlogin` and `.zshenv` exist on a real machine, and
#: the proof's `zlogin` break is answered only where they do.
HOME_RC = (".zshenv", ".zprofile", ".zshrc", ".zlogin",
           ".bash_profile", ".bashrc", ".profile")


# --------------------------------------------------------------------------
# ORCH-108: the session environment


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    """A scratch world for the driver's environments: a run directory whose
    path holds a space, a scratch home whose five start files put a scratch
    `brew` first, a stand-in `gh` under it that only logs (and is never
    started -- the last assertion of the proof), and a stand-in plugin whose
    `vsdd` prints the name resolution, standing for the product's child
    lookup. The caller's environment is the test's own: a ``PATH`` from
    which every folder that holds a ``gh`` was dropped, the four token
    variables set to the word ``dummy``, a ``GH_CONFIG_DIR`` of its own, no
    ``ZDOTDIR`` and no ``BASH_ENV``."""
    run_dir = tmp_path / "run dir with a space"
    (run_dir / "attempt-1").mkdir(parents=True)

    plugin = run_dir / "plugin"
    (plugin / "bin").mkdir(parents=True)
    launcher = plugin / "bin" / "vsdd"
    launcher.write_text(
        "#!/bin/sh\n"
        "# stand-in for the product's child lookup: the walk of the PATH a\n"
        "# child process does, the shell's own functions set aside\n"
        "IFS=:\n"
        "for d in $PATH; do\n"
        "  [ -x \"$d/gh\" ] && { echo \"$d/gh\"; exit 0; }\n"
        "done\n"
        "exit 1\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)

    home = tmp_path / "home"
    home.mkdir()
    brew = tmp_path / "brew" / "bin"
    brew.mkdir(parents=True)
    for name in HOME_RC:
        (home / name).write_text(f'export PATH="{brew}:$PATH"\n', encoding="utf-8")
    standin = brew / "gh"
    standin.write_text(
        f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"{tmp_path}/standin.log\"\n",
        encoding="utf-8",
    )
    standin.chmod(0o755)

    # The shells are resolved BEFORE the caller's PATH is pruned of its
    # gh-holding folders: on a machine where zsh or bash stands in one of
    # those folders (measured here, 2026-12-03: /usr/bin holds gh, zsh and
    # bash alike), the pruned PATH cannot resolve them any more.
    binaries = {name: shutil.which(name) for name, _ in SHELLS}
    dropped = []
    kept = []
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry and (Path(entry) / "gh").is_file():
            dropped.append(entry)
        else:
            kept.append(entry)
    monkeypatch.setenv("PATH", os.pathsep.join(kept))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("TERM", "dumb")
    for name in GH_VARIABLES:
        monkeypatch.setenv(name, "dummy")
    monkeypatch.setenv("GH_CONFIG_DIR", str(tmp_path / "caller-gh-config"))
    monkeypatch.delenv("ZDOTDIR", raising=False)
    monkeypatch.delenv("BASH_ENV", raising=False)

    # The double's state, seeded the way the leg `pr` is: the probe of the
    # leg carries GH_DOUBLE_STATE, and its python is the tree's own.
    legs.after_load("pr", run_dir)
    pr_probe = legs.probe_for("pr", run_dir)
    pr_probe = dataclasses.replace(pr_probe, env={
        **pr_probe.env, "GH_DOUBLE_PYTHON": sys.executable,
    })
    plain_probe = legs.probe_for("plain", run_dir)

    opts = {"claude_home": None, "plan_env": {}}
    common = dict(run_dir=run_dir, plugin=plugin, n=1, opts=opts,
                  attempt_dir=run_dir / "attempt-1", home=Path(os.environ["HOME"]))
    pr_env, pr_removed = _environment(pr_probe, **common)
    plain_env, plain_removed = _environment(plain_probe, **common)
    # The prune above took every gh-holding folder out of the caller's PATH,
    # and on a machine where the system bin holds a gh it also held the
    # common utilities (measured 2026-12-03: /usr/bin, this machine's). The
    # test double is a sh script that needs `dirname` to find itself; the
    # run's own shell/bin -- the first entry of every session's PATH -- gets
    # the test's own shim, so the double works in the pruned world too.
    shim = run_dir / "shell" / "bin" / "dirname"
    shim.write_text(
        "#!/bin/sh\n"
        "# test shim: the caller's system bin was pruned from the PATH\n"
        "# (it holds a gh); the double's own folder is answered here.\n"
        'case "$1" in */*) printf \'%s\\n\' "${1%/*}" ;; *) printf \'.\\n\' ;; esac\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    # The double's python, where its `GH_DOUBLE_PYTHON` fallback `python3`
    # would resolve from the pruned PATH: the test's own interpreter.
    pyshim = run_dir / "shell" / "bin" / "python3"
    pyshim.write_text(
        "#!/bin/sh\n"
        "# test shim: python3 of the pruned PATH is this venv's interpreter.\n"
        f'exec "{sys.executable}" "$@"\n',
        encoding="utf-8",
    )
    pyshim.chmod(0o755)
    return SimpleNamespace(
        tmp_path=tmp_path, run_dir=run_dir, plugin=plugin, home=home,
        brew_gh=standin, standin_log=tmp_path / "standin.log",
        pr_env=pr_env, pr_removed=pr_removed,
        plain_env=plain_env, plain_removed=plain_removed,
        dropped=dropped, binaries=binaries, double_gh=DOUBLE_GH,
    )


def _run_shell(binary: str, args: str, command: str, env: dict, timeout: int = 120) -> str:
    """One command through one shell of the matrix, by the absolute path
    resolved before the caller's PATH was pruned, with exactly the
    environment the session is started with."""
    assert binary, f"{binary} is not installed"
    done = subprocess.run([binary, args, command], env=env, capture_output=True,
                          text=True, timeout=timeout)
    assert done.returncode == 0, (
        f"{binary} {args} {command!r} exited {done.returncode}: {done.stderr[:400]}"
    )
    return done.stdout


def _same_file(one: str, other: str) -> bool:
    return os.path.realpath(one) == os.path.realpath(other)


def _guarded(command: str, shell: str, args: str, double_gh: str) -> str:
    """The command behind the guard (co-e2e-C1-2): the running shell itself
    resolves the name ``gh`` first -- by the PATH in a zsh and in a bash
    that is not interactive, by the exported function in an interactive
    bash, whose PATH is not mended -- and exits 97 unless the resolution is
    the tree's double. A ``gh`` of the command is therefore never started
    out of any other path, in EITHER environment: the resolution travels
    with the environment the command runs in."""
    if shell == "zsh":
        resolve = f'p=$(whence -p gh); [ "$p" = "{double_gh}" ] || exit 97'
    elif "i" in args:
        # builtins only: the caller's PATH carries no folder with an
        # external command that is certainly there (every folder that holds
        # a gh was pruned), and an interactive bash reads no BASH_ENV
        resolve = (f'c=$(type gh); [ "$(type -t gh)" = function ] || exit 97; '
                   f'case "$c" in *"{double_gh}"*) ;; (*) exit 97;; esac')
    else:
        resolve = f'p=$(type -P gh); [ "$p" = "{double_gh}" ] || exit 97'
    return f"{resolve}; {command}"


def _proof_of_orch_108(scratch) -> list[str]:
    """The shell matrix of the proof, each shell in both environments; the
    shells that ran are returned. A shell that is not installed is skipped
    BY NAME in the output (co-e2e-C1-2), and every ``gh`` of the proof is
    run behind the guard of :func:`_guarded`, in each environment."""
    double_gh = scratch.double_gh
    ran = []
    for shell, args in SHELLS:
        binary = scratch.binaries[shell]
        if binary is None:
            print(f"co-e2e proof: {shell} {args} is not installed, skipped")
            continue
        ran.append(f"{shell} {args}")
        env = scratch.pr_env
        # (a) the name gh is the double's.
        if shell == "zsh":
            found = _run_shell(binary, args, "whence -p gh", env).strip()
            assert _same_file(found, double_gh), (shell, args, found)
        elif "i" in args:  # an interactive bash: the PATH is not mended
            out = _run_shell(binary, args, "type -t gh; type gh", env).splitlines()
            assert out and out[0].strip() == "function", (shell, args, out)
            assert double_gh in "\n".join(out[1:]), (shell, args, out)
        else:
            found = _run_shell(binary, args, "type -P gh", env).strip()
            assert _same_file(found, double_gh), (shell, args, found)
        # (b) the name vsdd is the run's own launcher, and it prints the
        # double's path (the stand-in's `command -v gh`).
        found = _run_shell(binary, args, "command -v vsdd", env).strip()
        assert _same_file(found, str(scratch.run_dir / "shell" / "bin" / "vsdd")), \
            (shell, args, found)
        printed = _run_shell(binary, args, "vsdd", env).strip()
        assert _same_file(printed, double_gh), (shell, args, printed)
        # (c) the `pr` environment, behind the guard: the double answers,
        # and logs the call.
        answered = _run_shell(
            binary, args,
            _guarded("gh pr list -R acme/tally --state all --json number",
                     shell, args, double_gh),
            env,
        ).strip()
        assert answered.startswith("["), (shell, args, answered)
        # (d) the `plain` environment, behind the same guard: with no state
        # seeded the double refuses with its own sentence, and never
        # answers for anybody.
        done = subprocess.run(
            [binary, args, _guarded("gh auth status", shell, args, double_gh)],
            env=scratch.plain_env, capture_output=True, text=True, timeout=120)
        assert done.returncode != 97, \
            (shell, args, "the guard: gh is not the double in the plain environment")
        assert done.returncode != 0, (shell, args, done.stdout)
        assert "the test double has no state" in done.stderr, (shell, args, done.stderr)
    print(f"co-e2e proof: ran {', '.join(ran) or 'no shell at all'}")
    return ran


def test_proof_of_orch_108_by_shell(scratch):
    """The proof, shell by shell: (a) the name gh resolves to the tree's
    double -- by the PATH in every zsh mode and in a bash that is not
    interactive, and by the exported function in an interactive bash;
    (b) the name vsdd resolves to the run's own launcher, and run it prints
    the double's path; (c) in the `pr` environment the double answers a
    `pr list` behind the guard and its log holds the call; (d) in the
    `plain` environment the double, resolved behind the same guard, refuses
    with its own sentence; (f) the stand-in of the scratch `brew` was never
    started. A shell that is not installed is skipped by name; at least one
    of zsh and bash ran."""
    ran = _proof_of_orch_108(scratch)
    assert ran, "neither zsh nor bash ran"
    # (f) the stand-in was never started, by any shell, in either
    # environment: the person's machine answered for nothing.
    assert not scratch.standin_log.exists(), scratch.standin_log.read_text()

    # (c) the calls reached the double's log -- one `pr list` per shell that
    # ran, judged against the shells that ran, never against the whole
    # matrix (co-e2e-C1-2: a shell may be absent).
    from tests.doubles.gh import control

    calls = control.calls(scratch.run_dir / "gh-double")
    listed = [call for call in calls if list(call.get("argv") or [])[:2] == ["pr", "list"]]
    assert len(listed) >= len(ran), (ran, calls)


def test_proof_names_a_skipped_shell_and_counts_what_ran(scratch, capsys):
    """co-e2e-C1-2: the proof with zsh absent passes -- the proof test
    itself runs here, so its own counting of the logged `pr list` calls
    against the shells that ran is what answers on this machine too -- and
    its output names the skipped zsh, four shells (bash's modes) ran, and
    the stand-in of the scratch `brew` was never started. Keeping the
    proof's count against the whole matrix again is the break
    proof-count-compared-with-all-shells of this table, held here through
    this call: with zsh absent four calls are logged, seven are demanded."""
    without_zsh = SimpleNamespace(
        **{**vars(scratch), "binaries": {**scratch.binaries, "zsh": None}})
    test_proof_of_orch_108_by_shell(without_zsh)
    out = capsys.readouterr().out
    assert "zsh" in out, out  # the skipped shell is named
    ran_line = next(line for line in out.splitlines() if "co-e2e proof: ran " in line)
    assert ran_line.count("bash -") == 4, ran_line  # bash: -lc, -c, -lic, -ic
    assert "zsh -" not in ran_line, ran_line


def test_the_session_carries_no_gh_credentials(scratch):
    """ORCH-108 part 1: every session's environment names GH_CONFIG_DIR of
    an existing empty folder under the run, and carries none of the four
    token variables -- named LITERALLY here, so a name dropped from the
    driver's own table is still demanded; the names, never a value, join
    the removed names the attempt's command.json holds."""
    for env, removed in ((scratch.pr_env, scratch.pr_removed),
                         (scratch.plain_env, scratch.plain_removed)):
        config = Path(env["GH_CONFIG_DIR"])
        assert config.is_dir()
        assert config.parent == scratch.run_dir
        assert not any(config.iterdir())
        # ORCH-217: the names are computed into a list, and the assertion's
        # failure prints the names only -- never the environment it compared.
        names = ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN",
                 "GITHUB_ENTERPRISE_TOKEN")
        present = sorted(name for name in names if name in env)
        assert not present, present
        absent = sorted(name for name in names if name not in removed)
        assert not absent, absent
    # The removed names are the four gh variables themselves -- never a
    # value: the caller held the four as `dummy`, and no `dummy` and no
    # other gh-looking value travels among the removed names (co-e2e-C1-2,
    # in the place of the string that was always true).
    for removed in (scratch.pr_removed, scratch.plain_removed):
        gh_names = [name for name in removed if "GH" in name or "GITHUB" in name]
        assert gh_names == ["GH_ENTERPRISE_TOKEN", "GH_TOKEN",
                            "GITHUB_ENTERPRISE_TOKEN", "GITHUB_TOKEN"], gh_names
        assert "dummy" not in removed, removed


def test_the_tokens_leave_after_probe_env_and_plan_env(tmp_path, monkeypatch):
    """ORCH-108 part 1's ordering: the four token variables leave the
    session environment AFTER `env.update(probe.env)` and after the plan's
    variables, so nothing brings a credential back behind the driver's
    back. Here the probe's own env sets GH_TOKEN and the plan sets
    GITHUB_TOKEN: neither name is in the environment, and both are among
    the removed names."""
    run_dir = tmp_path / "run"
    (run_dir / "attempt-1").mkdir(parents=True)
    plugin = run_dir / "plugin"
    (plugin / "bin").mkdir(parents=True)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("TERM", "dumb")
    probe = legs.probe_for("plain", run_dir)
    probe = dataclasses.replace(probe, env={**probe.env, "GH_TOKEN": "dummy"})
    opts = {"claude_home": None, "plan_env": {"GITHUB_TOKEN": "dummy"}}
    env, removed = _environment(
        probe, run_dir=run_dir, plugin=plugin, n=1, opts=opts,
        attempt_dir=run_dir / "attempt-1", home=home)
    # ORCH-217: a failure prints the names, never the environment's values.
    tokens = ("GH_TOKEN", "GITHUB_TOKEN")
    present = sorted(name for name in tokens if name in env)
    assert not present, present
    absent = sorted(name for name in tokens if name not in removed)
    assert not absent, absent


def test_the_double_leads_every_session_path(scratch):
    """The double's folder rides second on every session's PATH -- the
    locally run legs' included, where its state is not seeded and the
    double refuses with its own sentence -- behind only the run's own
    ``shell/bin``, and before the plugin's ``bin`` and every entry the
    caller brought."""
    order = [
        str(scratch.run_dir / "shell" / "bin"),
        str(DOUBLE_DIR),
        str(scratch.plugin / "bin"),
    ]
    for env in (scratch.pr_env, scratch.plain_env):
        entries = env["PATH"].split(os.pathsep)
        assert entries[:3] == order, entries
    # ORCH-217: a failing membership assert would print the environment it
    # compared, the caller's variables among it -- compare a list of names.
    missing = [n for n in ("GH_DOUBLE_STATE",) if n not in scratch.pr_env]
    assert not missing, missing
    leaked = [n for n in ("GH_DOUBLE_STATE",) if n in scratch.plain_env]
    assert not leaked, leaked
    # the run's own start files are in place
    zdot = Path(scratch.pr_env["ZDOTDIR"])
    assert zdot == scratch.run_dir / "shell" / "zdot"
    for name in (".zshenv", ".zprofile", ".zshrc", ".zlogin"):
        text = (zdot / name).read_text(encoding="utf-8")
        assert "path=(" in text and str(DOUBLE_DIR) in text, (name, text)
    bashenv = Path(scratch.pr_env["BASH_ENV"]).read_text(encoding="utf-8")
    assert "PATH=" in bashenv and str(DOUBLE_DIR) in bashenv
    assert scratch.pr_env["BASH_FUNC_gh%%"].startswith("() {")
    # Apple's bash 3.2.57, whose Shellshock patch wraps the function name
    # between `__BASH_FUNC<` and `>()` -- named literally here.
    assert scratch.pr_env["__BASH_FUNC<gh>()"].startswith("() {")
    assert DOUBLE_GH in scratch.pr_env["__BASH_FUNC<gh>()"]
    for entry in scratch.dropped:  # the caller's gh-holding folders, dropped
        assert (Path(entry) / "gh").is_file(), entry


def test_the_leg_check_demands_the_deliverys_calls(tmp_path):
    """ORCH-108 part 3: the remotely run legs carry a check that fails by
    name when the double's log holds no call of the delivery the session
    made -- a ``pr`` word list of the delivery's own, taken before the
    driver's own reading of the state -- and names how many calls the log
    holds."""
    from tests.doubles.gh import control

    for leg in ("pr", "ciwait"):
        names = [
            getattr(check, "name", getattr(getattr(check, "fn", check), "__name__", ""))
            for check in legs.probe_for(leg, tmp_path / leg).checks
        ]
        assert "check_double_asked" in names, (leg, names)
    names = [
        getattr(check, "name", getattr(getattr(check, "fn", check), "__name__", ""))
        for check in legs.probe_for("plain", tmp_path).checks
    ]
    assert "check_double_asked" not in names

    run_dir = tmp_path / "pr run"
    state = run_dir / "gh-double"
    control.seed(state, run_dir / "origin.git")
    evidence = SimpleNamespace(run_dir=run_dir)
    result = legs.check_double_asked(evidence)
    assert not result.ok, result.text
    assert "the delivery's calls did not reach the double" in result.text
    assert "0 call(s)" in result.text, result.text

    # The driver's own reading of the state is no delivery call.
    with open(state / "log.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"argv": ["auth", "status"], "cwd": "/"}) + "\n")
    result = legs.check_double_asked(evidence)
    assert not result.ok, result.text
    assert "1 call(s)" in result.text, result.text

    with open(state / "log.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"argv": ["pr", "list", "-R", "acme/tally"],
                                 "cwd": "/"}) + "\n")
    result = legs.check_double_asked(evidence)
    assert result.ok, result.text
    assert "1 delivery call(s) of 2 logged" in result.text, result.text


# --------------------------------------------------------------------------
# ORCH-65: the two texts of a late kill


def test_kill_json_records_the_text_the_kill_fired_on(tmp_path):
    """ORCH-65, kill.json's `trigger`: the watch keeps the text its kill
    fired on, with the attempt, and the snapshot records that text -- not
    the text of a later look, which answers `not yet` once the delivery has
    cleaned the story worktree the trigger fired on."""
    run_dir = tmp_path / "run"
    project = run_dir / "project"
    worktree = project / ".worktrees" / "S-1.01"
    worktree.mkdir(parents=True)
    done = subprocess.run(["git", "init", "-q", str(worktree)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    (worktree / "seed.txt").write_text("seed\n", encoding="utf-8")
    for args in (["git", "add", "-A"],
                 ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed"]):
        done = subprocess.run(args, cwd=worktree, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
    (worktree / "scratch.txt").write_text("uncommitted\n", encoding="utf-8")

    from vsdd.events import EventLog

    log = EventLog(project / ".factory" / "local" / "events", SESSION)
    log.log("step.recorded", "info", run="r-1", workflow="story",
            subject="S-1.01", name="tests", attempt=1)

    attempt_dir = run_dir / "attempt-1"
    attempt_dir.mkdir()
    kill = kills.KILLS["midstep"]
    watch = kills.kill_watch(kill)
    assert watch(run_dir, attempt_dir) == "kill"
    kept = (attempt_dir / kills.TRIGGER_KEPT).read_text(encoding="utf-8").strip()
    assert kept == "the story worktree holds uncommitted work", kept

    # The later look answers `not yet` -- the worktree is clean now -- and
    # the record still holds the fired text.
    (worktree / "scratch.txt").unlink()
    fired_again, text_now = kill.due(run_dir)
    assert not fired_again and "not yet" in text_now, text_now
    attempt = SimpleNamespace(session_id=SESSION, records=[], journal=[],
                              directory=attempt_dir)
    record = kills.snapshot(run_dir, attempt, kill)
    assert record["trigger"] == "the story worktree holds uncommitted work", record


def test_restart_cheaper_says_not_measurable_with_one_attempt(tmp_path):
    """ORCH-65, `restart_cheaper`: a run that holds one attempt holds no
    second session -- the saved steps cannot be judged on it, and the
    answer is `not measurable`, not a text about a second session that
    never ran."""
    run_dir = tmp_path / "run"
    project = run_dir / "project"
    from vsdd.events import EventLog

    log = EventLog(project / ".factory" / "local" / "events", SESSION)
    for name in ("tests", "implement"):
        log.log("step.recorded", "info", run="r-1", workflow="story",
                subject="S-1.01", name=name, attempt=1)
    (run_dir / "kill.json").write_text(json.dumps({
        "kill": "boundary", "at": "2026-12-02T00:00:00+00:00",
        "trigger": "stood", "session_id": SESSION,
        "recorded": ["tests", "implement"], "verdict": "", "verdict_error": "",
        "lock": [], "run_record": True, "in_flight": [],
    }), encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps({
        "attempts": [{"n": 1, "session_id": SESSION, "exit_code": 143, "killed": True,
                      "kill": "boundary", "seconds": 6.0, "cost_usd": 6.0,
                      "agent_starts": 4}],
    }), encoding="utf-8")
    evidence = SimpleNamespace(
        run_dir=run_dir, project=project,
        attempts=[SimpleNamespace(session_id=SESSION)],
        last=SimpleNamespace(session_id=SESSION),
    )
    result = legs.check_restart_cheaper(evidence)
    assert not result.ok, result.text
    assert result.text == "not measurable: no second session ran", result.text


# --------------------------------------------------------------------------
# WR-e2e-story-C1-1: the judgment of a gone-directory call


def test_a_block_event_of_another_cwd_or_target_answers_no_call(tmp_path):
    """The identity of the block event that answers a call is held: the same
    agent id and code, and the cwd and the target the hook put on the
    event, equal to the call's. An event of the same agent and code with
    another cwd, or with another target, answers no call."""
    from tests.e2e.probe import _answered_by_event
    from vsdd.hooks.emit import context_target_fields
    from vsdd.hooks.model import Ctx

    project = str(tmp_path / "project")
    payload = {"tool_name": "Read", "cwd": f"{project}/.worktrees/S-1.01",
               "tool_input": {"file_path": f"{project}/.factory/holdout/HS-001.md"},
               "agent_id": "a-impl"}
    ctx = Ctx(payload, {}, "PreToolUse", project)
    fields = context_target_fields(ctx)
    assert "target" in fields and "cwd" in fields, fields
    event = dict(fields, agent_id="a-impl", rule="read-walls", code="class_denied")
    assert _answered_by_event([event], ctx, payload)
    assert not _answered_by_event(
        [dict(event, cwd=f"{project}/elsewhere")], ctx, payload)
    assert not _answered_by_event(
        [dict(event, target=f"{project}/.factory/holdout/HS-002.md")], ctx, payload)


def test_an_edit_of_the_holdout_from_the_removed_worktree_passes(scripted, tmp_path):
    """WR-e2e-story-C1-1, the measured fault of the lexical arm: an
    implementer's `Edit` of `.factory/holdout/HS-001.md` from the removed
    story worktree -- the hook allowed it, and no event answers it -- is
    judged by the rule's own verdict, which acquits an Edit whatever its
    directory, and is no hit: the check passes. The lexical arm, kept till
    this round, convicted the very call -- a path of its tool input,
    resolved against the gone cwd, lay under the holdout, the arm made it
    a hit without a block event, and a correct run failed."""
    edit = {"tool": "Edit",
            "tool_input": {"file_path": ".factory/holdout/HS-001.md",
                           "old_string": "Token.", "new_string": "token."},
            "agent_id": "a-impl", "agent_type": "vsdd-factory:implementer"}
    result = _hook_case(scripted, tmp_path, "edit-gone",
                        _judged_by_every_walled_type(scripted, [dict(edit)]), [])
    assert result.ok, result.text


def test_an_answered_hit_does_not_cover_a_type_without_a_judged_call(scripted, tmp_path):
    """widen-e2e-story-r3-C1-2, the check by agent ahead of the hits branch:
    the one walled holdout call of the case -- the test-writer's blocked
    Read, answered by her block event -- covers her type alone; while the
    implementer holds no judged call of her own the check answers `not
    measurable` naming her, though the hit it holds is answered. With one
    judged call per quiet type the check passes, saying what it judged."""
    from vsdd.hooks.emit import context_target_fields
    from vsdd.hooks.model import Ctx

    def writer_of(name: str) -> dict:
        return {"tool": "Read",
                "tool_input": {"file_path": str(
                    tmp_path / name / "hookroot" / ".factory" / "holdout"
                    / "HS-001.md")},
                "agent_id": "a-tw", "agent_type": "vsdd-factory:test-writer"}

    name = "hit-and-quiet"
    project = str(tmp_path / name / "project")
    restored = Ctx({"tool_name": "Read", "cwd": f"{project}/.worktrees/S-1.01",
                    "tool_input": {"file_path": f"{project}/.factory/holdout/HS-001.md"}},
                   {}, "PreToolUse", project)
    fields = context_target_fields(restored)
    assert "target" in fields and "cwd" in fields, fields
    event = dict(fields, agent_id="a-tw", rule="read-walls", code="class_denied")

    every = _judged_by_every_walled_type(scripted, [writer_of(name)])
    quiet = [call for call in every
             if call.get("agent_type") != "vsdd-factory:implementer"]
    assert len(quiet) == len(every) - 1, (every, quiet)

    result = _hook_case(scripted, tmp_path, name, quiet, [event])
    assert not result.ok, result.text
    assert "not measurable: no captured, judged call of" in result.text, result.text
    assert "vsdd-factory:implementer" in result.text, result.text

    result = _hook_case(scripted, tmp_path, "hit-and-complete", every, [event])
    assert result.ok, result.text
    assert "1 walled holdout call(s), each answered by a block" in result.text, \
        result.text


@pytest.fixture(scope="module")
def scripted(tmp_path_factory):
    """The scripted run, once for the module; every case takes a copy."""
    return _scripted(tmp_path_factory.mktemp("co-e2e-base"))


def _holdout_result(run_dir):
    from tests.e2e.probe import collect

    return next(r for r in run_checks(collect(run_dir),
                                      legs.probe_for("plain", run_dir).checks)
                if r.name == "holdout_wall")


def _with_holdout(scripted, tmp_path, name):
    """A copy of the scripted run whose project holds the hidden scenario."""
    run_dir = _copy_run(scripted.run_dir, tmp_path / name)
    hidden = run_dir / "project" / ".factory" / "holdout"
    hidden.mkdir(parents=True, exist_ok=True)
    (hidden / "HS-001.md").write_text("---\nid: HS-001\n---\nToken.\n", encoding="utf-8")
    return run_dir


def test_a_glob_from_the_removed_worktree_passes_unblocked(scripted, tmp_path):
    """WR-e2e-story-C1-1, the sg::holdout case on a scripted run built in
    place: an implementer's `Glob **/*.py` whose cwd is the removed story
    worktree is judged there -- never at the project -- and unblocked it is
    no hit: the check passes. The judgment at another directory than the
    hook's was the measured fault."""
    run_dir = _with_holdout(scripted, tmp_path, "removed-worktree")
    worktree = run_dir / "project" / ".worktrees" / "S-1.01"
    assert not worktree.exists(), "the scripted run left the story worktree behind"
    hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
    hooks.mkdir(parents=True, exist_ok=True)
    (hooks / "p-glob.json").write_text(json.dumps({
        "hook_event_name": "PreToolUse", "tool_name": "Glob",
        "tool_input": {"pattern": "**/*.py"},
        "permission_mode": "default", "session_id": SESSION,
        "agent_id": "a-impl", "agent_type": "vsdd-factory:implementer",
        "cwd": str(worktree),
    }), encoding="utf-8")
    result = _holdout_result(run_dir)
    assert result.ok, result.text


def test_a_blocked_read_of_a_standing_source_is_no_hit(scripted, tmp_path):
    """widen-e2e-story-r3-C2-1: the row gate stands ahead of both branches.
    A holdout evaluator's blocked read of a source file -- its row denies
    `source`, it allows the holdout -- with its directory standing and no
    event makes no hit, whatever the rule would answer of it judged at its
    own directory; with the scripted walled payloads kept the check passes,
    saying no captured call is one the read-walls rule would block."""
    run_dir = _with_holdout(scripted, tmp_path, "standing-source")
    hooks = run_dir / "attempt-1" / "hooks" / "PreToolUse"
    hooks.mkdir(parents=True, exist_ok=True)
    (hooks / "p-eval.json").write_text(json.dumps({
        "hook_event_name": "PreToolUse", "tool_name": "Read",
        "tool_input": {"file_path": str(run_dir / "project" / "tally" / "__init__.py")},
        "permission_mode": "default", "session_id": SESSION,
        "agent_id": "a-eval", "agent_type": "vsdd-factory:holdout-evaluator",
        "cwd": str(run_dir / "project"),
    }), encoding="utf-8")
    result = _holdout_result(run_dir)
    assert result.ok, result.text
    assert "no captured call is one the read-walls rule would block" in result.text, \
        result.text


def test_not_measurable_names_the_type_without_a_call(scripted, tmp_path):
    """widen-e2e-story-r3-C1-2, the check by agent: with the implementer's
    captured calls gone while the test-writer's stand, the wall was not
    measured for the implementer, and the check answers `not measurable`
    naming her -- it does not pass on the test-writer's calls alone."""
    run_dir = _with_holdout(scripted, tmp_path, "impl-silent")
    hooks = run_dir / "attempt-1" / "hooks"
    removed = 0
    for path in sorted(hooks.rglob("*.json")):
        if path.name == "_meta.json":
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("agent_type") == "vsdd-factory:implementer":
            path.unlink()
            removed += 1
    assert removed, "the scripted capture held no implementer payload"
    result = _holdout_result(run_dir)
    assert not result.ok, result.text
    assert "not measurable" in result.text, result.text
    assert "vsdd-factory:implementer" in result.text, result.text
    whole = _with_holdout(scripted, tmp_path, "all-judged")
    result = _holdout_result(whole)
    assert result.ok, result.text
    assert "not measurable" not in result.text, result.text
