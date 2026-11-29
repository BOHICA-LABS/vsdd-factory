"""The eight sandbox needs (plan doctor.md 7, ``ts:needs``, ``ts:lock``,
``ts:signing``). All ok on a real project; each need broken alone; the
destructive steps of 5.2 and 5.3 held by their own guards.
"""

from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path

import pytest

from tests.unit import _doctor_support as sup
from tests.unit import _repo

GH_LOGGED_IN = "#!/bin/sh\nprintf 'HTTP/2.0 200\\n\\n{\"login\": \"octo\"}\\n'\n"

GOOD_UV = """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "uv 0.12.23"
else
  echo "$HOME/.cache/uv/pythons/cpython-3.12.1"
fi
"""


@pytest.fixture
def home(tmp_path):
    # gh stands in; uv does not: a uv stand-in would shadow the real tool
    # the launcher's selftest runs, and GOOD_UV stays for the row tests
    out = sup.make_home(tmp_path)
    sup.standins(out, gh=GH_LOGGED_IN)
    return out


@pytest.fixture
def project(tmp_path):
    root = _repo.make_project(tmp_path / "unit")
    _repo.set_keys(root, "state", push=False)
    return root


@pytest.fixture
def clean_git_config(tmp_path, monkeypatch):
    """A global git config that is empty: this machine signs by default, and
    the signing cases must answer this repository's setting, not the
    person's."""
    cfg = tmp_path / "gitconfig"
    cfg.write_text("[user]\n\temail = doctor@example.test\n\tname = Doctor Test\n",
                   encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    return cfg


def run_doctor(root, home, extra_env=None):
    # tty=True: no caller key on a terminal unmeasures hooks.live instead of
    # failing it (D4); the sandbox rows are what these tests read
    code, out, err = sup.doctor(root, "doctor", "--json", home=home, environ=extra_env,
                                tty=True)
    return code, (json.loads(out) if out.strip().startswith("{") else None), err


def test_all_needs_ok_on_a_ready_project(project, home, clean_git_config):
    (project / "remote-bare").mkdir()
    subprocess.run(["git", "init", "-q", "--bare", "-b", "develop",
                    str(project / "remote-bare")], check=True, capture_output=True)
    _repo.set_keys(project, "project", languages=["python"])
    _repo.set_keys(project, "delivery", mode="pr")
    subprocess.run(["git", "-C", str(project), "remote", "add", "origin",
                    str(project / "remote-bare")], check=True, capture_output=True)
    env = {"PYTHONPYCACHEPREFIX": str(home / "pycache"),
           "GIT_CONFIG_GLOBAL": str(clean_git_config)}
    code, built, _err = run_doctor(project, home, env)
    assert sup.statuses_of(built, "sandbox.state-dir") == ["ok"]
    assert sup.statuses_of(built, "sandbox.worktrees-dir") == ["ok"]
    assert sup.statuses_of(built, "sandbox.git-worktrees") == ["ok"]
    assert sup.statuses_of(built, "sandbox.uv-cache") == ["ok"]
    assert sup.statuses_of(built, "sandbox.bytecode-cache") == ["ok"]
    assert sup.statuses_of(built, "sandbox.git-remote") == ["ok"]
    assert sup.statuses_of(built, "sandbox.host-api") == ["ok"]
    assert sup.statuses_of(built, "sandbox.signing") == ["skipped"]
    assert code == 0


def test_state_dir_broken_alone(project, home):
    (project / ".factory" / "local").mkdir(parents=True, exist_ok=True)
    (project / ".factory" / "local" / "keep.txt").write_text("x", encoding="utf-8")
    os.chmod(project / ".factory" / "local", 0o555)
    try:
        code, built, _err = run_doctor(project, home)
        line = sup.find_line(built, "sandbox.state-dir")
        assert line["status"] == "fail"
        assert "sandbox" in line["fix"]
    finally:
        os.chmod(project / ".factory" / "local", 0o755)


def test_worktrees_dir_as_a_file_fails(project, home):
    (project / ".worktrees").write_text("a file, not a directory\n", encoding="utf-8")
    code, built, _err = run_doctor(project, home)
    assert sup.find_line(built, "sandbox.worktrees-dir")["status"] == "fail"


def test_worktrees_made_by_the_call_go_again(project, home):
    """5.3: the directory this call made to probe is removed again; a
    test that asserts nothing proves nothing (WR-doctor-7 (5))."""
    made = project / ".worktrees"
    assert not made.exists(), "the fixture ships a .worktrees; this guard presumes not"
    code, built, _err = run_doctor(project, home)
    assert sup.find_line(built, "sandbox.worktrees-dir")["status"] == "ok"
    assert not made.exists(), "a .worktrees this call made is removed again"

    # one that was already there stays
    made.mkdir()
    (made / "kept.txt").write_text("x", encoding="utf-8")
    try:
        code, built, _err = run_doctor(project, home)
        assert sup.find_line(built, "sandbox.worktrees-dir")["status"] == "ok"
        assert made.is_dir() and (made / "kept.txt").is_file()
    finally:
        import shutil

        shutil.rmtree(made)


def test_uv_cache_unreachable_fails(project, home):
    from vsdd.doctor import checks_sandbox

    # the stand-in uv answers a cache directory the test home cannot take
    alone = sup.standins(home, uv="#!/bin/sh\necho /dev/null/nope/cache\n")
    env = sup.env_of(project, home=home, environ={"PATH": alone + ":/bin"})
    lines = checks_sandbox.uv_cache(env)
    assert lines[0].status == "fail", lines[0]
    assert "/dev/null/nope/cache" in lines[0].summary


def test_bytecode_cache_unset_unmeasured(project, home):
    from vsdd.doctor import checks_sandbox

    env = sup.env_of(project, home=home)
    assert checks_sandbox.bytecode_cache(env)[0].status == "unmeasured"
    env = sup.env_of(project, home=home,
                     environ={"PYTHONPYCACHEPREFIX": str(home / "pycache" / "x")})
    assert checks_sandbox.bytecode_cache(env)[0].status == "ok"


def test_no_remote_is_skipped(project, home):
    code, built, _err = run_doctor(project, home)
    assert sup.find_line(built, "sandbox.git-remote")["status"] == "skipped"


def test_dead_remote_fails(project, home, tmp_path):
    subprocess.run(["git", "-C", str(project), "remote", "add", "origin",
                    str(tmp_path / "does-not-exist.git")], check=True,
                   capture_output=True)
    code, built, _err = run_doctor(project, home)
    line = sup.find_line(built, "sandbox.git-remote")
    assert line["status"] == "fail"
    assert "origin" in line["summary"]


def test_host_api_reads_the_cached_status(project, home):
    from vsdd.doctor import checks_sandbox

    _repo.set_keys(project, "delivery", mode="pr")
    env = sup.env_of(project, home=home)
    env.cache["tool_status"] = {"tool": "gh", "found": True, "login": "octo",
                                "reason": ""}
    assert checks_sandbox.host_api(env)[0].status == "ok"
    env.cache["tool_status"] = {"tool": "gh", "found": True, "login": "",
                                "reason": "no_answer"}
    assert checks_sandbox.host_api(env)[0].status == "fail"
    env.cache["tool_status"] = {"tool": "gh", "found": False, "login": "",
                                "reason": "tool_missing"}
    assert checks_sandbox.host_api(env)[0].status == "unmeasured"
    # WR-doctor-17: an unreadable answer says what happened, never a wrong
    # login claim
    env.cache["tool_status"] = {"tool": "gh", "found": True, "login": "",
                                "reason": "answer_unreadable"}
    unreadable = checks_sandbox.host_api(env)[0]
    assert unreadable.status == "unmeasured"
    assert "answered what could not be read" in unreadable.summary
    assert "not logged in" not in unreadable.summary


# ---------------------------------------------------------- probe hygiene ---

def test_killed_probe_file_goes_next_run_stranger_stays(project, home):
    local = project / ".factory" / "local"
    local.mkdir(parents=True, exist_ok=True)
    # a pid this call reaped is certainly dead (WR-doctor-C1-2); a fixed
    # number names a live process on this machine
    child = subprocess.Popen(["true"])
    child.wait()
    leftover = local / f".vsdd-doctor-{child.pid}-deadbeef.tmp"
    leftover.write_text(f"vsdd-doctor {leftover.name}\n", encoding="utf-8")
    other = subprocess.Popen(["true"])
    other.wait()
    stranger = local / f".vsdd-doctor-{other.pid}-cafebabe.tmp"
    stranger.write_text("somebody else's bytes\n", encoding="utf-8")
    code, built, _err = run_doctor(project, home)
    assert not leftover.exists()
    assert stranger.exists()
    stranger.unlink()


def test_live_process_probe_file_is_not_swept(project, home):
    """WR-doctor-10: a probe file of a live process is that process's; the
    sweep takes only a dead pid's leftover."""
    from vsdd.doctor import proc

    local = project / ".factory" / "local"
    local.mkdir(parents=True, exist_ok=True)
    mine = local / f".vsdd-doctor-{os.getpid()}-feedface.tmp"
    mine.write_text(f"vsdd-doctor {mine.name}\n", encoding="utf-8")
    try:
        assert proc.probe_write(local) == ""
        assert mine.exists(), "a live process's probe file is not swept"
    finally:
        mine.unlink(missing_ok=True)


def test_concurrent_probes_answer_no_fault(project, home):
    """WR-doctor-10: two processes probing the same directory at the same
    time answer no fault."""
    import sys

    pydir = str(sup.PLUGIN / "py")
    worker = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from vsdd.doctor import proc;"
        "bad = [proc.probe_write(sys.argv[2]) for _ in range(40)];"
        "sys.exit(1 if any(bad) else 0)"
    )
    runners = [subprocess.Popen(
        [sys.executable, "-B", "-c", worker, pydir, str(project / ".factory" / "local")],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(2)]
    for runner in runners:
        out, err = runner.communicate(timeout=120)
        assert runner.returncode == 0, err.decode()


def test_probe_write_reports_unwritable(project, home):
    from vsdd.doctor import proc

    target = project / ".factory" / "locked"
    target.mkdir(parents=True, exist_ok=True)
    os.chmod(target, 0o555)
    try:
        assert proc.probe_write(target) != ""
    finally:
        os.chmod(target, 0o755)


# ------------------------------------------------------------------ ts:lock ---

def _index_lock_path(project: Path) -> Path:
    raw = subprocess.run(
        ["git", "-C", str(project / ".factory"), "rev-parse", "--git-path",
         "index.lock"],
        capture_output=True, text=True, check=True).stdout.strip()
    part = Path(raw)
    return part if part.is_absolute() else project / ".factory" / part


def test_real_mount_index_untouched(project, home):
    lock_free = _index_lock_path(project)
    assert not lock_free.exists()
    before = (project / ".factory" / ".git").is_file()
    if before:
        index = project / ".factory" / ".git"
        digest_before = index.read_bytes()
    else:
        git_dir = subprocess.run(
            ["git", "-C", str(project / ".factory"), "rev-parse", "--git-dir"],
            capture_output=True, text=True, check=True).stdout.strip()
        index = Path(git_dir) / "index" if Path(git_dir).is_absolute() \
            else project / ".factory" / git_dir / "index"
        digest_before = index.read_bytes()
    code, built, _err = run_doctor(project, home)
    assert sup.find_line(built, "sandbox.git-worktrees")["status"] == "ok"
    assert index.read_bytes() == digest_before


def test_foreign_index_lock_unmeasured_and_kept(project, home):
    lock = _index_lock_path(project)
    lock.write_bytes(b"foreign\n")
    try:
        code, built, _err = run_doctor(project, home)
        line = sup.find_line(built, "sandbox.git-worktrees")
        assert line["status"] == "unmeasured"
        assert lock.exists()
    finally:
        lock.unlink()


def test_flush_lock_held_by_a_child_unmeasured(project, home):

    acquired = threading.Event()
    release = threading.Event()

    def hold():
        from vsdd.state import store

        with store.locked(project, "flush.lock", wait=0.5):
            acquired.set()
            release.wait(10)

    worker = threading.Thread(target=hold, daemon=True)
    worker.start()
    try:
        assert acquired.wait(5)
        code, built, _err = run_doctor(project, home)
        line = sup.find_line(built, "sandbox.git-worktrees")
        assert line["status"] == "unmeasured"
        assert "flush.lock" in line["summary"]
    finally:
        release.set()
        worker.join(10)


def test_git_fault_on_the_index_fails(project, home, monkeypatch):
    from vsdd.state.gitrun import GitError

    real_git = _real_git()

    def fake_git(cwd, *args, **kw):
        if args and args[0] == "update-index":
            raise GitError("git update-index: disk full", 128, "disk full")
        return real_git(cwd, *args, **kw)

    monkeypatch.setattr("vsdd.state.gitrun.git", fake_git)
    code, built, _err = run_doctor(project, home)
    line = sup.find_line(built, "sandbox.git-worktrees")
    assert line["status"] == "fail"
    assert "128" in line["summary"] or "disk full" in line["summary"]


def test_index_write_uses_force_write_index(project, home, monkeypatch):
    """ts:lock's break (WR-doctor-7 (1)): the row runs the index write the
    way a commit does, ``--force-write-index``; ``--refresh`` writes nothing
    and must not pass this guard."""
    seen = []
    real_git = _real_git()

    def spy(cwd, *args, **kw):
        if args and args[0] == "update-index":
            seen.append(args)
        return real_git(cwd, *args, **kw)

    monkeypatch.setattr("vsdd.state.gitrun.git", spy)
    code, built, _err = run_doctor(project, home)
    assert sup.find_line(built, "sandbox.git-worktrees")["status"] == "ok"
    assert seen, "the row never ran the index write"
    assert any("--force-write-index" in args for args in seen), seen


def _real_git():
    from vsdd.state import gitrun

    return gitrun.git


# --------------------------------------------------------------- ts:signing ---

def _configure_signing(root, gpg_program: Path | None):
    if gpg_program is not None:
        subprocess.run(["git", "-C", str(root), "config", "commit.gpgsign", "true"],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(root), "config", "gpg.program",
                        str(gpg_program)], check=True, capture_output=True)
    else:
        subprocess.run(["git", "-C", str(root), "config", "commit.gpgsign", "false"],
                       check=True, capture_output=True)


def test_signing_four_cases(project, home, tmp_path, clean_git_config):
    from vsdd.doctor import checks_sandbox

    person = {"GIT_CONFIG_GLOBAL": str(clean_git_config)}

    # unset: skipped
    env = sup.env_of(project, home=home, environ=person)
    assert checks_sandbox.signing(env)[0].status == "skipped"
    # false: skipped
    _configure_signing(project, None)
    env = sup.env_of(project, home=home, environ=person)
    assert checks_sandbox.signing(env)[0].status == "skipped"

    # a passing gpg.program: ok, and the repository gains no object
    signer = tmp_path / "signer.sh"
    signer.write_text('#!/bin/sh\ncat >/dev/null\n'
                      'echo "[GNUPG:] SIG_CREATED " >&2\necho FAKE-SIG\n',
                      encoding="utf-8")
    signer.chmod(0o755)
    _configure_signing(project, signer)
    counts_before = _count_objects(project)
    env = sup.env_of(project, home=home, environ=person)
    line = checks_sandbox.signing(env)[0]
    assert line.status == "ok"
    assert _count_objects(project) == counts_before

    # a failing gpg.program: fail
    killer = tmp_path / "killer.sh"
    killer.write_text("#!/bin/sh\necho nope >&2\nexit 1\n", encoding="utf-8")
    killer.chmod(0o755)
    _configure_signing(project, killer)
    env = sup.env_of(project, home=home, environ=person)
    assert checks_sandbox.signing(env)[0].status == "fail"


def _count_objects(root) -> int:
    done = subprocess.run(["git", "-C", str(root), "count-objects", "-v"],
                          capture_output=True, text=True, check=True)
    table = dict(line.split(": ", 1) for line in done.stdout.splitlines() if ": " in line)
    return int(table.get("count", "0")) + int(table.get("in-pack", "0"))


def test_signing_scratch_is_removed_whole(project, home, tmp_path, monkeypatch,
                                          clean_git_config):
    """WR-doctor-9: the signing probe's scratch directory is removed whole,
    object subdirectories with it, from a temporary folder the test owns."""
    import tempfile

    from vsdd.doctor import checks_sandbox

    scratch_root = tmp_path / "sign-scratch"
    scratch_root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch_root))
    signer = tmp_path / "signer-ok.sh"
    signer.write_text('#!/bin/sh\ncat >/dev/null\n'
                      'echo "[GNUPG:] SIG_CREATED " >&2\necho FAKE-SIG\n',
                      encoding="utf-8")
    signer.chmod(0o755)
    _configure_signing(project, signer)
    env = sup.env_of(project, home=home,
                     environ={"GIT_CONFIG_GLOBAL": str(clean_git_config)})
    line = checks_sandbox.signing(env)[0]
    assert line.status == "ok"
    assert list(scratch_root.glob("vsdd-doctor-signing-*")) == [], \
        "the signing scratch stays behind in the temporary folder"


def test_signing_without_identity_is_unmeasured(project, home, tmp_path,
                                                clean_git_config):
    """WR-doctor-7 (6): commit.gpgsign true but no author identity is a case
    of its own, unmeasured, never a fail."""
    from vsdd.doctor import checks_sandbox

    empty = tmp_path / "empty-gitconfig"
    empty.write_text("", encoding="utf-8")
    subprocess.run(["git", "-C", str(project), "config", "commit.gpgsign", "true"],
                   check=True, capture_output=True)
    environ = {
        "GIT_CONFIG_GLOBAL": str(empty),
        "GIT_AUTHOR_NAME": "", "GIT_AUTHOR_EMAIL": "",
        "GIT_COMMITTER_NAME": "", "GIT_COMMITTER_EMAIL": "",
    }
    env = sup.env_of(project, home=home, environ=environ)
    lines = checks_sandbox.signing(env)
    assert lines[0].status == "unmeasured"
    assert "identity" in lines[0].summary
