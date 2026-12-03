"""The terminal shim (plan doctor.md 7, ``tsh:install``, ``tsh:resolve``,
``tsh:runs``): the installer's states and refusals, D11's resolver through
the real shim script, and the run through the resolved copy.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

import pytest

from tests.tool_path import interpreter_env
from tests.unit import _doctor_support as sup
from vsdd.doctor import shim

REAL_PATH = os.pathsep.join([sup.uv_bin_dir(), "/usr/bin", "/bin"])


@pytest.fixture
def home(tmp_path):
    out = sup.make_home(tmp_path)
    sup.standins(out)  # an empty stand-ins dir: the real uv must shine through
    return out


def shim_path(home):
    return home / ".local" / "bin" / "vsdd"


def run_shim(home, *args, cwd=None, extra_env=None, shell="sh"):
    environment = {
        "HOME": str(home),
        "CLAUDE_CONFIG_DIR": str(home / ".claude"),
        "PATH": REAL_PATH,
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    # where uv keeps its interpreters: the test's scratch HOME hides the real
    # folder and no PATH entry brings it back (run 46950733850, the macOS legs)
    environment.update(interpreter_env())
    environment.update(extra_env or {})
    return subprocess.run([shell, str(sup.PLUGIN / "py" / "vsdd" / "doctor" / "shim.sh"),
                           *args], cwd=cwd, env=environment, capture_output=True,
                          text=True, timeout=300)


def plugin_copy(base, name="vsdd-factory@acme", version="1.0.0", scope="project",
                project=None, with_bin=True):
    """One plugin install on disk, and its installed_plugins.json entry."""
    install = base / "plugins-cache" / name.replace("@", "-") / version
    if with_bin:
        (install / "bin").mkdir(parents=True, exist_ok=True)
        (install / "bin" / "vsdd").write_text("#!/bin/sh\necho RAN " + str(install) + "\n",
                                              encoding="utf-8")
        os.chmod(install / "bin" / "vsdd", 0o755)
    (install / "py").mkdir(parents=True, exist_ok=True)
    entry = {"scope": scope, "installPath": str(install), "version": version}
    if project is not None:
        entry["projectPath"] = str(project)
    return entry, install


def write_installed(home, plugins: dict):
    target = home / ".claude" / "plugins" / "installed_plugins.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"plugins": plugins}), encoding="utf-8")
    return target


# --------------------------------------------------------------- tsh:install ---

def test_install_states_and_digest(tmp_path, home):
    target = shim_path(home)
    assert shim.state(dict(os.environ, HOME=str(home))) == "absent"
    path, action = shim.install({"HOME": str(home)})
    assert action == "written" and Path(path) == target
    mode = stat.S_IMODE(target.stat().st_mode)
    assert mode & 0o755 == 0o755
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    assert digest == hashlib.sha256(shim.script_bytes()).hexdigest()
    assert shim.state({"HOME": str(home)}) == "current"
    assert shim.install({"HOME": str(home)})[1] == "unchanged"
    assert target.read_bytes() == shim.script_bytes()


def test_old_digest_replaced(tmp_path, home, monkeypatch):
    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)
    old = target.parent / "old-shim"
    old.write_bytes(shim.script_bytes() + b"# an older release\n")
    monkeypatch.setattr(shim, "OLD_SHIMS",
                        (hashlib.sha256(old.read_bytes()).hexdigest(),))
    target.write_bytes(old.read_bytes())
    assert shim.state({"HOME": str(home)}) == "old"
    assert shim.install({"HOME": str(home)})[1] == "replaced"
    assert shim.state({"HOME": str(home)}) == "current"


def test_foreign_symlink_directory_and_no_home(tmp_path, home):
    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)

    target.write_text("#!/bin/sh\nrm -rf /\n", encoding="utf-8")
    assert shim.state({"HOME": str(home)}) == "foreign"
    with pytest.raises(Exception) as excinfo:
        shim.install({"HOME": str(home)})
    assert "not a shim this plugin wrote" in str(excinfo.value)

    target.unlink()
    target.symlink_to("/bin/true")
    assert shim.state({"HOME": str(home)}) == "foreign"

    target.unlink()
    target.mkdir()
    assert shim.state({"HOME": str(home)}) == "foreign"

    assert shim.state({}) is None
    with pytest.raises(Exception):
        shim.install({})
    assert not target.parent.joinpath("vsdd").exists() or target.is_dir()


def dead_pid() -> int:
    """A pid that is certainly dead: a child this call started, waited for
    and reaped (WR-doctor-C1-2: a fixed number names a live process on this
    machine, where pids reach past 99999)."""
    child = subprocess.Popen(["true"])
    child.wait()
    return child.pid


def test_kill_leaves_the_tmp_swept_and_the_target_whole(tmp_path, home):
    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)
    left = target.parent / f".vsdd-{dead_pid()}.tmp"
    left.write_bytes(shim.script_bytes()[:100])  # a kill's half-written copy
    stranger = target.parent / f".vsdd-{dead_pid()}.tmp"
    stranger.write_bytes(b"totally different bytes\n")
    shim.install({"HOME": str(home)})
    assert not left.exists()
    assert stranger.exists()
    assert target.read_bytes() == shim.script_bytes()
    stranger.unlink()


def test_live_process_temp_is_not_swept(tmp_path, home):
    """WR-doctor-10: a .vsdd-<pid>.tmp of a live process is that install's;
    only a dead pid's leftover goes."""
    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)
    sleeper = subprocess.Popen(["sleep", "30"])
    live = target.parent / f".vsdd-{sleeper.pid}.tmp"
    live.write_bytes(shim.script_bytes()[:100])
    try:
        shim.install({"HOME": str(home)})
        assert live.exists(), "a live process's temporary is not swept"
    finally:
        sleeper.terminate()
        sleeper.wait()
        live.unlink(missing_ok=True)


def test_own_pid_leftover_is_reclaimed(tmp_path, home):
    """The temp named for this pid is this pid's own: a killed earlier run's
    half copy does not refuse the next install."""
    import os

    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)
    left = target.parent / f".vsdd-{os.getpid()}.tmp"
    left.write_bytes(shim.script_bytes()[:10])
    shim.install({"HOME": str(home)})
    assert target.read_bytes() == shim.script_bytes()
    assert not left.exists()


def test_own_pid_non_prefix_temp_keeps_the_refusal(tmp_path, home):
    """WR-doctor-C1-3: a ``.vsdd-<own pid>.tmp`` holding anything but a
    partial copy of the shim is never written into and never unlinked: the
    install refuses, the file stays."""
    import os

    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)
    left = target.parent / f".vsdd-{os.getpid()}.tmp"
    left.write_bytes(b"somebody else's bytes\n")
    refused = False
    try:
        shim.install({"HOME": str(home)})
    except Exception as exc:  # noqa: BLE001 - the refusal is the contract
        refused = True
        assert "could not be written" in str(exc)
    assert refused, "a non-prefix temp under our pid must refuse, not be overwritten"
    assert left.exists(), "the temp under our pid that this call did not write stays"
    assert not target.exists(), "no shim was put in place under a refusal"


def test_install_goes_through_replace_and_a_raising_replace_refuses(
        tmp_path, home, monkeypatch):
    """WR-doctor-7 (4): the target is put in place by os.replace from a
    temporary beside it, never written in place; a replace that raises
    refuses and leaves the target whole."""
    import os

    target = shim_path(home)
    target.parent.mkdir(parents=True, exist_ok=True)
    real_replace = os.replace
    seen = []

    def spy(src, dst, *args, **kwargs):
        seen.append((src, dst))
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", spy)
    shim.install({"HOME": str(home)})
    assert seen, "the install never went through os.replace"
    assert seen[-1][1] == target
    assert target.read_bytes() == shim.script_bytes()

    # an old shim replaced while replace itself fails: refused, target whole
    old = target.parent / "old-shim-bytes"
    old.write_bytes(shim.script_bytes() + b"# older\n")
    import hashlib

    monkeypatch.setattr(shim, "OLD_SHIMS",
                        (hashlib.sha256(old.read_bytes()).hexdigest(),))
    target.write_bytes(old.read_bytes())

    def boom(src, dst, *args, **kwargs):
        raise OSError("the disk went away")

    monkeypatch.setattr(os, "replace", boom)
    try:
        shim.install({"HOME": str(home)})
        raised = False
    except Exception as exc:  # noqa: BLE001 - the refusal is the contract
        raised = True
        assert "could not be written" in str(exc)
    assert raised, "a failed replace must refuse"
    assert target.read_bytes() == old.read_bytes()


def test_resolver_bare_key_is_not_matched(tmp_path, home):
    """WR-doctor-14: the grammar is ``vsdd-factory@<marketplace>``; a bare
    ``vsdd-factory`` key is not the resolver's and is refused with M6."""
    entry, _install = plugin_copy(tmp_path, name="vsdd-factory", project=tmp_path)
    write_installed(home, {"vsdd-factory": [entry]})
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 2
    assert "vsdd-factory is not installed for" in done.stderr


# --------------------------------------------------------------- tsh:resolve ---

def test_resolver_direct_hit_and_below(tmp_path, home):
    entry, install = plugin_copy(tmp_path, project=tmp_path)
    write_installed(home, {"vsdd-factory@acme": [entry]})
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_resolver_project_path_above_the_directory(tmp_path, home):
    entry, install = plugin_copy(tmp_path, project=tmp_path)
    write_installed(home, {"vsdd-factory@acme": [entry]})
    below = tmp_path / "deep" / "deeper"
    below.mkdir(parents=True)
    done = run_shim(home, cwd=below)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_resolver_sibling_does_not_match(tmp_path, home):
    entry, _install = plugin_copy(tmp_path, project=tmp_path / "proj")
    fallback, install = plugin_copy(tmp_path, name="vsdd-factory@other",
                                    scope="user")
    write_installed(home, {"vsdd-factory@acme": [entry],
                           "vsdd-factory@other": [fallback]})
    proj2 = tmp_path / "proj2"
    proj2.mkdir()
    done = run_shim(home, cwd=proj2)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_resolver_nested_longest_wins(tmp_path, home):
    near_entry, near = plugin_copy(tmp_path, name="vsdd-factory@a",
                                   project=tmp_path, with_bin=False)
    far_entry, far = plugin_copy(tmp_path, name="vsdd-factory@b",
                                 project=tmp_path / "inner")
    write_installed(home, {"vsdd-factory@a": [near_entry],
                           "vsdd-factory@b": [far_entry]})
    inner = tmp_path / "inner"
    inner.mkdir()
    done = run_shim(home, cwd=inner)
    assert done.returncode == 0, done.stderr
    assert f"RAN {far}" in done.stdout


def test_resolver_nothing_matches_m6(tmp_path, home):
    write_installed(home, {"other-plugin@x": [{"scope": "user",
                                               "installPath": "/nowhere"}]})
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 2
    assert "vsdd-factory is not installed for" in done.stderr
    assert "installed_plugins.json" in done.stderr


def test_resolver_bad_file_m6(tmp_path, home):
    target = home / ".claude" / "plugins" / "installed_plugins.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{not json", encoding="utf-8")
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 2
    assert "not installed for" in done.stderr


def test_resolver_two_user_entries_refused(tmp_path, home):
    first, _ = plugin_copy(tmp_path, name="vsdd-factory@a", scope="user")
    second, _ = plugin_copy(tmp_path, name="vsdd-factory@b", scope="user")
    write_installed(home, {"vsdd-factory@a": [first], "vsdd-factory@b": [second]})
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 2
    assert "two user entries" in done.stderr


def test_resolver_minus_c(tmp_path, home):
    entry, install = plugin_copy(tmp_path, project=tmp_path / "pro j é")
    write_installed(home, {"vsdd-factory@acme": [entry]})
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    done = run_shim(home, "-C", str(tmp_path / "pro j é"), cwd=elsewhere)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_resolver_space_and_accent_directory(tmp_path, home):
    entry, install = plugin_copy(tmp_path, project=tmp_path / "pro j é")
    write_installed(home, {"vsdd-factory@acme": [entry]})
    where = tmp_path / "pro j é"
    where.mkdir()
    done = run_shim(home, cwd=where)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


# ------------------------------------------------------------------ tsh:runs ---

def test_shim_runs_the_resolved_copy(tmp_path, home):
    entry, install = plugin_copy(tmp_path, project=tmp_path)
    write_installed(home, {"vsdd-factory@acme": [entry]})
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_shim_names_the_update_command(tmp_path, home):
    entry, install = plugin_copy(tmp_path, project=tmp_path, with_bin=False)
    write_installed(home, {"vsdd-factory@acme": [entry]})
    done = run_shim(home, cwd=tmp_path)
    assert done.returncode == 2
    assert "has no bin/vsdd" in done.stderr
    assert "claude plugin update vsdd-factory@acme" in done.stderr

    # the remedy, applied by a claude stand-in that performs the command
    claude = home / "standins" / "claude"
    claude.parent.mkdir(parents=True, exist_ok=True)
    body = (
        "#!/bin/sh\n"
        f"mkdir -p '{install}/bin'\n"
        f"printf '#!/bin/sh\\necho FIXED\\n' > '{install}/bin/vsdd'\n"
        f"chmod 755 '{install}/bin/vsdd'\n"
    )
    claude.write_text(body, encoding="utf-8")
    claude.chmod(claude.stat().st_mode | 0o755)
    # the person runs the remedy: the stand-in `claude` performing the update
    subprocess.run([str(claude)], check=True, capture_output=True)
    fixed = run_shim(home, cwd=tmp_path)
    assert fixed.returncode == 0, fixed.stderr
    assert "FIXED" in fixed.stdout


def test_shim_script_laws(tmp_path, home):
    text = (sup.PLUGIN / "py" / "vsdd" / "doctor" / "shim.sh").read_text(
        encoding="utf-8")
    assert text.startswith("#!/bin/sh\n")


@pytest.mark.parametrize("shell", ["sh", "bash", "dash"])
def test_shim_runs_under_the_posix_shells(tmp_path, home, shell):
    """shim.sh promises sh, bash and dash (WR-doctor-16); a shell that is
    not installed is skipped."""
    import shutil

    if shutil.which(shell) is None:
        pytest.skip(f"{shell} is not installed")
    entry, install = plugin_copy(tmp_path, project=tmp_path)
    write_installed(home, {"vsdd-factory@acme": [entry]})
    done = run_shim(home, cwd=tmp_path, shell=shell)
    assert done.returncode == 0, done.stderr
    assert f"RAN {install}" in done.stdout


def test_launcher_ties_of_the_shim(tmp_path, home):
    """The shim's uv message is the launcher's own text, and the machine
    row's floor message is the launcher's own value, never a copy
    (WR-doctor-7 (7), WR-doctor-11)."""
    from vsdd.doctor import checks_machine

    launcher = (sup.PLUGIN / "py" / "launch.sh").read_text(encoding="utf-8")
    for line in launcher.splitlines():
        if line.startswith("msg_uv_missing_cli="):
            message = line.split("=", 1)[1].strip().strip('"')
            break
    else:
        raise AssertionError("launch.sh has no msg_uv_missing_cli")
    assert message in (sup.PLUGIN / "py" / "vsdd" / "doctor" / "shim.sh").read_text(
        encoding="utf-8")
    floor = None
    for line in launcher.splitlines():
        if line.startswith("msg_py_floor="):
            floor = line.split("=", 1)[1].strip().strip('"')
            break
    else:
        raise AssertionError("launch.sh has no msg_py_floor")
    env = sup.env_of(None, home=home)
    assert checks_machine._msg_py_floor(env.plugin_root) == floor
    assert "uv python install 3.12" in checks_machine._msg_py_floor(env.plugin_root)
