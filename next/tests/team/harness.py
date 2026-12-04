"""The two-clone harness (plan team-harness 3.1, spec proof-team.md "The
harness").

``make_team`` turns a project made by any one-clone builder into a bare
repository with clone A (remote ``shared``), clone B (``upstream``) and a
plain working copy C. Around it: the real ``vsdd`` run in a clone as a
person, an agent's tool call or neither, alone or at once, under that
clone's identity and clock; the remote's faults; a record of each git call;
the delivery double's store, shared; a long-history builder; a local sshd.

Every remote is a bare repository under the directory ``make_team`` was
given; no command of the harness reaches a network host, and no child
environment carries the person's real ``HOME``.
"""

from __future__ import annotations

import os
import secrets
import shlex
import shutil
import signal
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

from .gitlog import Call, read_calls  # noqa: F401 - re-exported (3.1)

TESTS = Path(__file__).resolve().parent
NEXT = TESTS.parents[1]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
CLI = PLUGIN / "py" / "cli.py"
DD = NEXT / "tests" / "doubles" / "gh"
BINS = TESTS / "bin"
CLOCKPATH = TESTS / "clockpath"

ADDRESS = "https://github.com/acme/tally.git"
B_SKEW = -10800

_CLONE_NAMES = ("a", "b", "c")


class Person:
    """A git identity of the team: A is Ada, B is Grace, C is Hand."""

    def __init__(self, name: str, email: str):
        self.name = name
        self.email = email

    def __repr__(self):
        return f"Person({self.name!r}, {self.email!r})"


ADA = Person("Ada", "ada@example.test")
GRACE = Person("Grace", "grace@example.test")
HAND = Person("Hand", "hand@example.test")


class HarnessError(Exception):
    """The harness raises nothing else; ``code`` names the case."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code


def _stat_state(pid: int) -> "str | None":
    """The process state of ``/proc/<pid>/stat`` — the letter after the
    closing bracket of the command name, which may itself hold spaces and
    brackets — or ``None`` where /proc is absent (macOS)."""
    try:
        text = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    close = text.rfind(")")
    if close < 0:
        return None
    fields = text[close + 1:].split()
    return fields[0] if fields else None


def pid_live(pid: int) -> bool:
    """Whether the pid runs: the signal-zero probe succeeds and, where /proc
    tells states, the process is no zombie. The hosted job's container runs
    PID 1 ``tail -f /dev/null``, which reaps no orphan: a process whose
    parent died before it stays a zombie for the life of the container, and
    ``kill(pid, 0)`` succeeds for one — the plain probe read a zombie as a
    live process, the reader reads it as gone. One reader serves the whole
    harness: ``Sshd.clients``, the hold's live markers, the hook's
    ``alive``, the tests that wait a kill out."""
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return _stat_state(pid) != "Z"


class Result:
    """How one child ended: exited, the limit passed, or refused (3.1)."""

    def __init__(self, code, out: str, err: str, data: dict, timed_out: bool):
        self.code = code
        self.out = out
        self.err = err
        self.data = data
        self.timed_out = timed_out

    def __repr__(self):
        return f"Result(code={self.code!r}, timed_out={self.timed_out!r}, data={self.data!r})"


def marker(clone, *, session: str, agent_type: str) -> str:
    """Write one caller marker in the clone and answer its key (Q13): the
    real ``vsdd.hooks.model.Ctx``, built as ``hooks/main.py`` builds it, is
    given to ``caller.write_marker``. The agent caller's marker carries the
    shipped verdict in the runner's own shape (ORCH-215: the fence's
    ``tests.unit.caller_markers``) — a run command of the doubled agent
    reaches the command's own answer."""
    from tests.unit.caller_markers import shipped
    from vsdd.hooks.caller import write_marker
    from vsdd.hooks.model import Ctx

    key = secrets.token_hex(16)
    payload = {
        "hook_event_name": "TeamHarness",
        "session_id": session,
        "agent_id": "",
        "agent_type": agent_type,
        "cwd": str(clone.root),
    }
    ctx = Ctx(payload, dict(clone.env()), "test", str(clone.root))
    ctx.origin = shipped()
    write_marker(ctx, key, clone.root)
    return key


class Running:
    """A child the harness started and has not waited for yet."""

    def __init__(self, clone, argv, env, *, master, proc, timeout):
        self._clone = clone
        self._argv = argv
        self._env = env
        self._master = master
        self._proc = proc
        self._timeout = timeout

    def finish(self, timeout: "float | None" = None) -> Result:
        bound = self._timeout if timeout is None else timeout
        try:
            out, err = self._proc.communicate(timeout=max(bound, 0.0))
            code, timed_out = self._proc.returncode, False
        except subprocess.TimeoutExpired:
            self._clone.kill_group(self._proc)
            try:
                # the reap is bounded too: an orphan that still holds the
                # pipes is not waited out (no unbounded wait anywhere)
                out, err = self._proc.communicate(timeout=10.0)
            except subprocess.TimeoutExpired:
                raise HarnessError(
                    "not_reaped",
                    f"{self._proc.pid}: the killed group still holds its pipes",
                ) from None
            code, timed_out = None, True
        finally:
            _retire_master(self._master)
        return _result(code, out, err, timed_out)


class Clone:
    """One clone of the team: its home, its root, its identity and clock."""

    def __init__(self, team, name, root, home, remote_name, person, skew=0):
        self.team = team
        self.name = name
        self.root = Path(root)
        self.home = Path(home)
        self.remote_name = remote_name
        self.person = person
        self.skew = skew
        self.logdir = self.home / "gitlog"
        self.logdir.mkdir(parents=True, exist_ok=True)
        self._fetch_ctl = None
        self.init_result = None

    # --------------------------------------------------------------- env ---

    def env(self, *, extra: dict | None = None) -> dict:
        """The closed environment of the clone (3.1); ``extra`` wins."""
        real_git = shutil.which("git")
        if real_git is None:
            raise HarnessError("no_git", "git is not on the path")
        values = {
            "PATH": os.pathsep.join(
                _dedupe(
                    [
                        str(BINS),
                        str(DD),
                        *self.team.path,
                        str(Path(real_git).resolve().parent),
                        str(Path(sys.executable).resolve().parent),
                        "/usr/bin",
                        "/bin",
                    ]
                )
            ),
            "HOME": str(self.home),
            "LC_ALL": "C",
            "GIT_CONFIG_GLOBAL": str(self.home / ".gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "PYTHONPATH": str(CLOCKPATH),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TEAM_GIT_LOG": str(self.logdir),
            "TEAM_REAL_GIT": str(Path(real_git).resolve()),
            "TEAM_HOOK_PYTHON": sys.executable,
            "TEAM_GH": str(DD / "gh"),
            "GH_DOUBLE_STATE": str(self.team.store),
            "GH_DOUBLE_PYTHON": sys.executable,
        }
        if self.skew:
            values["TEAM_CLOCK_SKEW"] = str(self.skew)
        if self.team.real_ssh:
            values["TEAM_REAL_SSH"] = self.team.real_ssh
            values["TEAM_SSH_KNOWN"] = str(self.team.known_hosts)
        if self.team.ssh_pids_dir is not None:
            values["TEAM_SSH_PIDS"] = str(self.team.ssh_pids_dir)
        if self._fetch_ctl is not None:
            values["TEAM_FETCH_CTL"] = str(self._fetch_ctl)
        if extra:
            values.update(extra)
        return values

    # ------------------------------------------------------------ children --

    def _prepare(self, who, session, agent_type, extra):
        if who not in ("person", "agent", "none"):
            raise HarnessError("bad_who", f"who is person, agent or none: {who!r}")
        env = self.env(extra=extra)
        if who == "agent":
            where = session or f"team-{self.name}"
            key = marker(self, session=where, agent_type=agent_type)
            env["VSDD_CALLER"] = key
        return env

    @staticmethod
    def kill_group(proc):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass

    def _child(self, argv, env, who):
        if not argv or not all(isinstance(word, str) for word in argv):
            raise HarnessError("bad_argv", "the argv must be a sequence of strings")
        if who == "person":
            import pty

            master, slave = pty.openpty()
            proc = subprocess.Popen(
                argv,
                cwd=str(self.root),
                env=env,
                stdin=slave,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
            os.close(slave)
            return proc, master
        proc = subprocess.Popen(
            argv,
            cwd=str(self.root),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        return proc, None

    def start(self, argv, *, who="none", session="", agent_type="", extra=None,
              timeout=120.0) -> Running:
        env = self._prepare(who, session, agent_type, extra)
        proc, master = self._child(list(argv), env, who)
        return Running(self, argv, env, master=master, proc=proc, timeout=timeout)

    def run(self, argv, *, who="none", session="", agent_type="", extra=None,
            timeout=120.0) -> Result:
        env = self._prepare(who, session, agent_type, extra)
        proc, master = self._child(list(argv), env, who)
        try:
            try:
                out, err = proc.communicate(timeout=max(timeout, 0.0))
                code, timed_out = proc.returncode, False
            except subprocess.TimeoutExpired:
                self.kill_group(proc)
                try:
                    # bounded as in finish(): an orphan that still holds the
                    # pipes is not waited out
                    out, err = proc.communicate(timeout=10.0)
                except subprocess.TimeoutExpired:
                    raise HarnessError(
                        "not_reaped",
                        f"{proc.pid}: the killed group still holds its pipes",
                    ) from None
                code, timed_out = None, True
        finally:
            _retire_master(master)
        return _result(code, out, err, timed_out)

    # ---------------------------------------------------------------- vsdd --

    def vsdd(self, *args, who="agent", **same) -> Result:
        return self.run(
            [sys.executable, "-B", str(CLI), "-C", str(self.root), *args],
            who=who,
            **same,
        )

    def start_vsdd(self, *args, who: str = "agent", **same) -> Running:
        return self.start(
            [sys.executable, "-B", str(CLI), "-C", str(self.root), *args],
            who=who,
            **same,
        )

    # ----------------------------------------------------------------- git --

    def git(self, *args, check=True, extra=None) -> str:
        done = subprocess.run(
            ["git", *args],
            cwd=str(self.root),
            env=self.env(extra=extra),
            capture_output=True,
            text=True,
        )
        if check and done.returncode != 0:
            raise HarnessError(
                "git_failed", f"git {' '.join(args)}: {done.stderr.strip()}"
            )
        return done.stdout

    def git_calls(self) -> "list[Call]":
        return read_calls(self.logdir)

    def record(self) -> "dict | None":
        from vsdd.state.clone import clone_read

        return clone_read(self.root)

    # --------------------------------------------------------- the link -----

    @property
    def link(self) -> Path:
        return self.team.directory / "remote" / f"{self.name}.git"

    def offline(self):
        """Take the clone's link to the bare repository away (5.3): only a
        symbolic link to the team's bare repository is unlinked."""
        link = self.link
        if not link.is_symlink() or Path(link).resolve() != self.team.bare.resolve():
            raise HarnessError("not_link", f"{link} is not the team's link")
        link.unlink()

    def online(self):
        """Put the clone's link back."""
        link = self.link
        if not link.is_symlink():
            if link.exists():
                raise HarnessError("not_link", f"{link} is not free for the link")
            os.symlink(self.team.bare.name, link)

    def hold_fetches(self, *, seconds=None):
        """Hold this clone's fetches and listings (3.2, T3): its
        ``remote.<name>.uploadpack`` runs the harness's wrapper, whose rule
        is armed by the remote's one ``_arm`` — the old rule's signals go,
        and a live marker is ``hold_in_use`` (5.3)."""
        directory = self.team.remote.arm_fetch(self.name, seconds=seconds)
        self._fetch_ctl = directory
        self.git("config", f"remote.{self.remote_name}.uploadpack", str(BINS / "upload-pack"))
        from .remote import Hold

        return Hold(directory)


class Outsider:
    """C: a plain working copy with no plugin and no harness machinery."""

    def __init__(self, root, home, bare, person=HAND):
        self.root = Path(root)
        self.home = Path(home)
        self.bare = Path(bare)
        self.person = person

    def _env(self, *, bypass: bool) -> dict:
        real_git = shutil.which("git")
        values = {
            "PATH": os.pathsep.join(
                _dedupe(
                    [
                        str(Path(real_git).resolve().parent),
                        str(Path(sys.executable).resolve().parent),
                        "/usr/bin",
                        "/bin",
                    ]
                )
            ),
            "HOME": str(self.home),
            "LC_ALL": "C",
            "GIT_CONFIG_GLOBAL": str(self.home / ".gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "XDG_CONFIG_HOME": str(self.home / ".config"),
        }
        if bypass:
            values["TEAM_BYPASS"] = "1"
        return values

    def git(self, *args, check=True, bypass=True) -> str:
        done = subprocess.run(
            ["git", *args],
            cwd=str(self.root),
            env=self._env(bypass=bypass),
            capture_output=True,
            text=True,
        )
        if check and done.returncode != 0:
            raise HarnessError("git_failed", f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout

    def commit_on(self, base: str, message: str) -> str:
        """One empty hand commit on top of ``base``; the new head."""
        self.git("checkout", "-q", "--detach", base)
        self.git("commit", "--allow-empty", "-qm", message)
        return self.git("rev-parse", "HEAD").strip()

    def commit(self, branch, changes, message) -> str:
        """Apply ``changes`` ({path: text | None}) on ``branch``, commit and
        answer the new head."""
        self.git("checkout", "-q", "-B", branch)
        for path, text in (changes or {}).items():
            where = self.root / path
            if text is None:
                if where.exists():
                    where.unlink()
                continue
            where.parent.mkdir(parents=True, exist_ok=True)
            where.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").strip()

    def push(self, branch, commit="", *, force=False, delete=False, bypass=True) -> Result:
        if force or delete:
            self._prove_team_origin()
        argv = ["git", "push"]
        if force:
            argv.append("--force")
        if delete:
            argv.append("origin")
            argv.append(f":refs/heads/{branch}")
        elif commit:
            argv.append("origin")
            argv.append(f"{commit}:refs/heads/{branch}")
        else:
            argv.append("origin")
            argv.append(branch)
        done = subprocess.run(
            argv, cwd=str(self.root), env=self._env(bypass=bypass),
            capture_output=True, text=True,
        )
        return _result(done.returncode, done.stdout, done.stderr, False)

    def _prove_team_origin(self):
        """5.3's guard: C forces or deletes only while its ``origin`` is the
        team's bare repository (``to:force_proof``)."""
        url = self.git("remote", "get-url", "origin", check=False).strip()
        try:
            resolved = Path(url).resolve()
        except OSError:
            resolved = None
        if not url or resolved != self.bare.resolve():
            raise HarnessError(
                "not_team_origin", f"{url or '(no origin)'} is not the team's bare repository"
            )


class Team:
    """The team of 3.1: the clones, the remote, the double's store."""

    def __init__(self, directory: Path, address: str, path: "tuple[str, ...]"):
        self.directory = Path(directory)
        self.address = address
        self.path = list(path)
        self.remote_dir = self.directory / "remote"
        self.bare = self.remote_dir / "bare.git"
        self.ctl = self.remote_dir / "ctl"
        self.store = self.remote_dir / "gh"
        self.git_home = self.directory / "git-home"
        self.known_hosts = self.remote_dir / "known_hosts"
        self.token = secrets.token_hex(8)
        self.real_ssh = shutil.which("ssh")
        self.clones: "list[Clone]" = []
        self.a: "Clone | None" = None
        self.b: "Clone | None" = None
        self.c: "Outsider | None" = None
        self.remote = None
        self.ssh_pids_dir = None
        self._sshd = None
        self._closed = False

    def _env(self) -> dict:
        """The closed environment of every git the team starts itself (the
        launch notes' fourth correction): a scratch ``HOME`` and git
        configuration under the team directory, never the person's."""
        self.git_home.mkdir(parents=True, exist_ok=True)
        return closed_git_env(self.git_home)

    # -- construction -------------------------------------------------------

    def _build(self, project, team: bool, root_name=None):
        from tests.unit._repo import set_keys
        from vsdd.state.commits import flush

        env = self._env()

        # A first, and its remote check, before anything of the team's own
        # is created (3.1: refused, nothing created)
        a_root = project(self.directory / "a")
        if root_name is not None and (
            not root_name
            or "/" in root_name
            or root_name in (".", "..")
        ):
            raise HarnessError(
                "bad_root",
                f"root_name {root_name!r} is no single member of a path: the "
                "builder's root must be one directory below <directory>/a",
            )
        if root_name is not None and a_root != self.directory / "a" / root_name:
            raise HarnessError(
                "bad_root",
                f"{a_root} is not the named root {self.directory / 'a' / root_name}: "
                "the builder's root must be a direct child of <directory>/a, named "
                "as asked",
            )
        probe = _git_run(["remote"], a_root, env)
        if probe.strip():
            raise HarnessError("has_remote", f"{a_root} already has a git remote")
        integration = _git_run(["symbolic-ref", "--short", "HEAD"], a_root, env).strip()

        self.remote_dir.mkdir(parents=True, exist_ok=True)
        self.known_hosts.touch()
        self.ctl.mkdir(parents=True)
        (self.ctl / ".team-harness").write_text(self.token, encoding="utf-8")
        _git_run(
            ["init", "-q", "--bare", "-b", integration, str(self.bare)],
            self.directory, env,
        )
        for phase in ("pre", "post"):
            hook = self.bare / "hooks" / f"{phase}-receive"
            body = (
                f"#!/bin/sh\nexec sh {shlex.quote(str(BINS / 'receive-hook'))}"
                f" {phase} {shlex.quote(str(self.ctl))}\n"
            )
            try:
                hook.write_text(body, encoding="utf-8")
            except OSError as problem:
                raise HarnessError("git_failed", f"{hook}: {problem}") from None
            hook.chmod(0o755)
        os.symlink(self.bare.name, self.remote_dir / "a.git")
        from .remote import Remote

        self.remote = Remote(self)

        # clone A, its remote and its identity (3.1, in order)
        self.a = self._adopt("a", "shared", a_root, ADA, 0)
        self.a.git("remote", "add", "shared", self.address)
        self.a.git("config", f"url.{self.remote_dir / 'a.git'}.insteadOf", self.address)
        self.a.git("config", "user.name", ADA.name)
        self.a.git("config", "user.email", ADA.email)
        # A's keys and flush run under A's closed environment, not the
        # runner's (the launch notes' fourth correction)
        with _environ(self.a.env()):
            set_keys(a_root, "delivery", mode="pr", ci="required")
            set_keys(a_root, "state", push=True)
            flushed = flush(a_root, "team-harness: make_team")
        if not flushed.get("ok"):
            raise HarnessError(
                "flush_failed", str(flushed.get("error") or flushed.get("state"))
            )
        self.a.git("push", "-u", "shared", integration)
        from vsdd.state.mount import STATE_BRANCH

        self.a.git("push", "-u", "shared", STATE_BRANCH)

        if team:
            # Q13's three steps, in order, after the first flush and push
            from vsdd.state.clone import clone_new
            from vsdd.state.mount import STATE_BRANCH

            head = self.a.git("rev-parse", STATE_BRANCH).strip()
            with _environ(self.a.env()):
                clone_new(
                    a_root, how="switched", label="clone-a", remote_head=head
                )
                set_keys(a_root, "team", enabled=True)
            answer = self.a.vsdd("sync", "--json", who="person")
            if answer.code != 0 or not answer.data.get("ok") \
                    or answer.data.get("state") != "synced":
                raise HarnessError(
                    "sync_failed",
                    str(answer.data) + (answer.err.strip() and " / " + answer.err.strip() or ""),
                )

        from tests.doubles.gh import control

        control.seed(self.store, self.bare)

        self.b = self.clone(
            "b", "upstream", person=GRACE, skew=B_SKEW, label="clone-b",
            root_name=root_name,
        )
        c_home = self.directory / "c"
        c_home.mkdir()
        _git_run(["clone", "-q", str(self.bare), str(c_home / "work")], c_home, env)
        self._identity(c_home / "work", HAND, env)
        self.c = Outsider(c_home / "work", c_home, self.bare)

    def clone(self, name, remote_name, *, person, skew=0, depth=None, label="",
              init=True, root_name=None) -> Clone:
        if skew > 0:
            raise HarnessError("bad_skew", f"{skew} is above 0")
        leaf = root_name if root_name is not None else "proj"
        home = self.directory / name
        if (home / leaf).exists():
            raise HarnessError("exists", str(home / leaf))
        source = str(self.bare) if not depth else f"file://{self.bare}"
        argv = ["clone", "-q", "-o", remote_name]
        if depth:
            argv += ["--depth", str(depth)]
        (home).mkdir(parents=True, exist_ok=True)
        argv += [source, leaf]
        _git_run(argv, home, self._env())
        root = home / leaf
        self._identity(root, person, self._env())
        clone = self._adopt(name, remote_name, root, person, skew)
        link = self.remote_dir / f"{name}.git"
        if not link.is_symlink():
            os.symlink(self.bare.name, link)
        clone.git("config", f"url.{link}.insteadOf", self.address)
        clone.git("remote", "set-url", remote_name, self.address)
        if depth:
            # the rewrite through the link answers a shallow clone too (T3)
            clone.git("fetch", "--depth", str(depth), remote_name)
        if init:
            words = ["init"]
            if label:
                words += ["--label", label]
            answer = clone.vsdd(*words, "--json", who="person")
            if answer.code != 0:
                raise HarnessError(
                    "init_failed", answer.err.strip() or answer.out.strip()
                )
            clone.init_result = answer
        return clone

    @staticmethod
    def _identity(root: Path, person: Person, env: dict):
        _git_run(["config", "user.name", person.name], root, env)
        _git_run(["config", "user.email", person.email], root, env)

    def _adopt(self, name, remote_name, root, person, skew) -> Clone:
        home = self.directory / name
        clone = Clone(self, name, root, home, remote_name, person, skew)
        self.clones.append(clone)
        return clone

    # -- the life of the team -------------------------------------------------

    def sshd(self):
        from .sshd import Sshd

        if self._sshd is not None and self._sshd.alive:
            raise HarnessError("sshd_running", "stop the running sshd first")
        self.ssh_pids_dir = self.directory / "ssh-pids"
        self._sshd = Sshd(
            home=self.directory / "sshd", pids=self.ssh_pids_dir
        )
        return self._sshd

    def require_records(self):
        for clone in (self.a, self.b):
            if clone is not None and clone.record() is None:
                raise HarnessError(
                    "no_record",
                    f"{clone.name} has no clone record; build the team with "
                    "make_team(team=True)",
                )

    def close(self):
        if self._closed:
            return
        self._closed = True
        # every step runs even when one before it failed, and the first
        # HarnessError is raised after all three, so a clear that times out
        # leaves the links and the sshd seen to (WR-team-harness-C1-1)
        problem: "HarnessError | None" = None
        try:
            self.remote.clear()
        except HarnessError as taken:
            problem = taken
        for clone in self.clones:
            try:
                clone.online()
            except HarnessError:
                pass
        if self._sshd is not None:
            try:
                self._sshd.stop()
            except HarnessError as taken:
                if problem is None:
                    problem = taken
        overran = self.remote.take_overran()
        if overran:
            problem = problem or HarnessError(
                "hold_overran", f"a hold of {overran} was never released"
            )
        if problem is not None:
            raise problem

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def _retire_master(master):
    if master is not None:
        try:
            os.close(master)
        except OSError:
            pass


def _result(code, out, err, timed_out) -> Result:
    text = out.decode("utf-8", "surrogateescape") if isinstance(out, bytes) else out
    problem = err.decode("utf-8", "surrogateescape") if isinstance(err, bytes) else err
    data = {}
    if not timed_out and text.strip().startswith("{"):
        import json

        try:
            loaded = json.loads(text)
            if isinstance(loaded, dict):
                data = loaded
        except ValueError:
            data = {}
    return Result(code, text, problem, data, timed_out)


def _dedupe(items):
    seen, out = set(), []
    for one in items:
        if one not in seen:
            seen.add(one)
            out.append(one)
    return out


def closed_git_env(home: Path) -> dict:
    """A closed environment for a git the harness starts outside a clone
    (3.1): a scratch ``HOME`` and git configuration, never the person's
    global or system configuration."""
    git = shutil.which("git")
    if git is None:
        raise HarnessError("no_git", "git is not on the path")
    return {
        "PATH": os.pathsep.join(
            _dedupe(
                [
                    str(Path(git).resolve().parent),
                    str(Path(sys.executable).resolve().parent),
                    "/usr/bin",
                    "/bin",
                ]
            )
        ),
        "HOME": str(home),
        "LC_ALL": "C",
        "GIT_CONFIG_GLOBAL": str(Path(home) / ".gitconfig"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "XDG_CONFIG_HOME": str(Path(home) / ".config"),
    }


def _git_run(argv, cwd, env) -> str:
    """One git of the harness's own: the one door to ``git_failed``, so no
    ``CalledProcessError`` escapes the harness (3.1: it raises nothing
    else)."""
    done = subprocess.run(
        ["git", *argv], cwd=str(cwd), env=env, capture_output=True, text=True
    )
    if done.returncode != 0:
        raise HarnessError(
            "git_failed", f"git {' '.join(argv)}: {done.stderr.strip()}"
        )
    return done.stdout


@contextmanager
def _environ(values: dict):
    """``os.environ`` scoped to a block: the product code called inside runs
    its own git children under the closed environment, not the runner's."""
    previous = dict(os.environ)
    os.environ.clear()
    os.environ.update({key: value for key, value in values.items()})
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(previous)


def loopback_bindable() -> bool:
    """Whether this process can bind a loopback port at all (platform item
    80): the sshd tests measure it and skip on it."""
    import socket

    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", 0))
            return True
        except OSError:
            return False


def make_team(
    directory,
    *,
    project=None,
    team: bool = False,
    address: str = ADDRESS,
    path: "tuple[str, ...]" = (),
    root_name=None,
) -> Team:
    """Build the team of plan 3.1 under ``directory``; refused, nothing of
    the team's own is created. A refusal after the project builder ran
    leaves that builder's tree (A's checkout) in place; every tree of the
    team itself — ``remote/``, the clones, the store — is only created
    after the checks.

    ``root_name`` is the name of the root the project builder returned
    (H1): the builder's root must be a direct child of ``<directory>/a``
    named exactly that — ``bad_root`` otherwise, the remote not made — and
    clone B is made at ``<directory>/b/<root_name>`` instead of
    ``<directory>/b/proj``."""
    directory = Path(directory)
    if project is None:
        project = _default_project
    if shutil.which("git") is None:
        raise HarnessError("no_git", "git is not on the path")
    probe = directory
    while not probe.exists():
        probe = probe.parent
    inside = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=str(probe), env=closed_git_env(directory / "git-home"),
        capture_output=True, text=True,
    )
    if inside.returncode == 0 and inside.stdout.strip() == "true":
        raise HarnessError("inside_work_tree", str(directory))
    for name in ("remote", *_CLONE_NAMES):
        if (directory / name).exists():
            raise HarnessError("exists", str(directory / name))
    built = Team(directory, address=address, path=tuple(path))
    built._build(project, team=team, root_name=root_name)
    return built


def _default_project(directory):
    from tests.unit import gate_project, story_ready

    return story_ready.make_project(directory, product=gate_project.SAMPLE)
