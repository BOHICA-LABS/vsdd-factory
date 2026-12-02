"""The launcher's unmounted line (plan widen/wave-2/status.md 3.7;
P3OPS-23). tl — the line under sh and dash."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from tests.hooks import runner_helpers as helpers

LAUNCH_SH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "launch.sh"

_INTERPRETERS = [name for name in ("sh", "dash") if shutil.which(name)]

THE_LINE = (
    "vsdd-factory: this clone has factory state that is not mounted, so the "
    "factory gates are off here. Run /vsdd-factory:setup in this session to mount it."
)

#: ORCH-90: the anti-hang bound of one launcher call in ``_brief``, sized for
#: a loaded machine — the launcher over the test's configuration of 40,009
#: lines took 9.5 s of wall time (0.66 s of processor) under sh at a load
#: average of 468 — so 180 s keeps the call nearly twentyfold inside the
#: bound while a wedged child still ends the test. It bounds every call of
#: the helper; it measures nothing about the launcher: the cap of 20,000
#: lines stays measured by what the launcher prints (the line absent when
#: the ref sits behind the cap).
CALL_SECONDS = 180


def _brief(project: Path, interpreter: str, mode: str = "brief") -> str:
    # CLAUDE_PROJECT_DIR is scrubbed: the finder reads the project under test,
    # never a directory an ambient variable points at (finding WR-status-10).
    environment = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    result = subprocess.run(
        [interpreter, str(LAUNCH_SH), "hook", mode],
        cwd=project,
        capture_output=True,
        text=True,
        input="",
        timeout=CALL_SECONDS,
        env=environment,
    )
    return result.stdout


def _clone_with_remote_ref(tmp_path: Path, *, packed: bool, remote: str | None) -> Path:
    project = tmp_path / "clone"
    project.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "develop", str(project)], check=True)
    subprocess.run(["git", "config", "user.email", "f@example.test"], cwd=project, check=True)
    subprocess.run(["git", "config", "user.name", "F"], cwd=project, check=True)
    (project / "README.md").write_text("x\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=project, check=True)
    subprocess.run(["git", "commit", "-qm", "initial"], cwd=project, check=True)
    subprocess.run(["git", "pack-refs", "--all"], cwd=project, check=True)
    if remote:
        subprocess.run(["git", "remote", "add", remote, str(tmp_path / "unused.git")], check=True, cwd=project)
    if packed:
        subprocess.run(
            ["git", "update-ref", f"refs/remotes/{remote}/factory-artifacts", "HEAD"],
            cwd=project, check=True,
        )
        subprocess.run(["git", "pack-refs", "--all"], cwd=project, check=True)
    return project


def test_unmounted_line_under_every_interpreter(tmp_path):
    assert _INTERPRETERS, "neither sh nor dash found"
    for interpreter in _INTERPRETERS:
        # loose local branch
        project = _clone_with_remote_ref(tmp_path / interpreter / "loose", packed=False, remote=None)
        subprocess.run(
            ["git", "update-ref", "refs/heads/factory-artifacts", "HEAD"], cwd=project, check=True
        )
        out = _brief(project, interpreter)
        assert THE_LINE in out, interpreter
        # packed on a named remote
        packed = _clone_with_remote_ref(
            tmp_path / interpreter / "packed", packed=True, remote="shared"
        )
        out = _brief(packed, interpreter)
        assert THE_LINE in out, interpreter


def test_no_ref_is_silent_and_so_are_the_other_modes(tmp_path):
    for interpreter in _INTERPRETERS:
        project = _clone_with_remote_ref(tmp_path / interpreter / "plain", packed=False, remote=None)
        assert _brief(project, interpreter) == ""
        assert _brief(project, interpreter, "gate") == ""
        assert _brief(project, interpreter, "notify") == ""


def test_git_file_or_mounted_project_is_not_flagged(tmp_path):
    """A mounted factory project never gets the unmounted line — whatever
    else the launcher's brief mode says."""
    for interpreter in _INTERPRETERS:
        project = helpers.make_project(tmp_path / interpreter / "factory")
        assert THE_LINE not in _brief(project, interpreter)


def test_agrees_with_detect_over_the_fixtures(tmp_path):
    """The tie (tl::agrees): over shapes of repository, the launcher's line
    and `detect` answer alike — the line exactly where detect says
    `unmounted`."""
    from vsdd.state.mount import detect

    loose_local = tmp_path / "agree" / "loose-local"
    subprocess.run(["mkdir", "-p", str(loose_local)], check=True)
    project = _clone_with_remote_ref(loose_local, packed=False, remote=None)
    subprocess.run(
        ["git", "update-ref", "refs/heads/factory-artifacts", "HEAD"], cwd=project, check=True
    )
    assert THE_LINE in _brief(project, "sh")
    assert detect(project) == "unmounted"

    packed_remote = _clone_with_remote_ref(
        tmp_path / "agree" / "packed-origin", packed=True, remote="origin"
    )
    assert THE_LINE in _brief(packed_remote, "sh")
    assert detect(packed_remote) == "unmounted"

    plain = _clone_with_remote_ref(tmp_path / "agree" / "plain", packed=False, remote=None)
    assert THE_LINE not in _brief(plain, "sh")
    assert detect(plain) in ("none", "unmounted")
    if detect(plain) == "unmounted":
        assert False, "detect flags unmounted with no factory ref"


def test_the_line_in_every_mode_on_a_clone_that_has_the_ref(tmp_path):
    """P3OPS-23 (tl::line, B7): on a clone holding the ref, the line is the
    SessionStart (brief) answer; the gate and notify modes stay silent but
    the run is a clean one (finding WR-status-11)."""
    assert _INTERPRETERS
    for interpreter in _INTERPRETERS:
        project = _clone_with_remote_ref(
            tmp_path / interpreter / "ref", packed=False, remote=None
        )
        subprocess.run(
            ["git", "update-ref", "refs/heads/factory-artifacts", "HEAD"],
            cwd=project, check=True, capture_output=True,
        )
        assert THE_LINE in _brief(project, interpreter, "brief"), interpreter
        assert _brief(project, interpreter, "gate") == "", interpreter
        assert _brief(project, interpreter, "notify") == "", interpreter


def test_the_finder_gives_up_past_twenty_thousand_lines(tmp_path):
    """5.1's row: a packed-refs file over 20,000 lines is given up silently
    — no line, no error, however late the ref sits (finding WR-status-10)."""
    project = _clone_with_remote_ref(tmp_path / "fat", packed=False, remote=None)
    subprocess.run(
        ["git", "update-ref", "refs/heads/factory-artifacts", "HEAD"],
        cwd=project, check=True, capture_output=True,
    )
    subprocess.run(["git", "pack-refs", "--all"], cwd=project, check=True, capture_output=True)
    packed = project / ".git" / "packed-refs"
    lines = packed.read_text(encoding="utf-8").splitlines()
    fat = [
        f"{index:04x}{'0' * 36} refs/heads/filler-{index}"
        for index in range(20_500)
    ]
    packed.write_text("\n".join(fat + lines) + "\n", encoding="utf-8")  # the ref sits past the cap
    for interpreter in _INTERPRETERS:
        assert THE_LINE not in _brief(project, interpreter), interpreter
        assert _brief(project, interpreter, "gate") == "", interpreter


def test_a_git_file_instead_of_a_directory_is_silent(tmp_path):
    """5.1's row: ``.git`` a file — no walk, no line. The finder's own
    ``[ -d .git ]`` guard is the home of this row (finding WR-status-10,
    B5): it answers before the configuration reader is reached, and the
    configuration-file check behind it holds the same row for a ``.git``
    file that carries no directory."""
    project = _clone_with_remote_ref(tmp_path / "gitfile", packed=False, remote=None)
    subprocess.run(
        ["git", "update-ref", "refs/heads/factory-artifacts", "HEAD"],
        cwd=project, check=True, capture_output=True,
    )
    (project / ".git").rename(project / ".git.real")
    (project / ".git").write_text("gitdir: .git.real\n", encoding="utf-8")
    for interpreter in _INTERPRETERS:
        assert THE_LINE not in _brief(project, interpreter), interpreter


def test_a_remote_name_with_a_backslash_is_skipped(tmp_path):
    """3.7: a remote whose name carries a backslash is skipped — the reader
    is a shell built-in, not git, and detect measures (finding WR-status-10,
    B6). The loose ref behind such a name gives no line."""
    project = _clone_with_remote_ref(tmp_path / "backslash", packed=False, remote=None)
    config = project / ".git" / "config"
    config.write_text(
        config.read_text(encoding="utf-8")
        + '[remote "ba\\d"]\n\turl = /unused/foreign.git\n',
        encoding="utf-8",
    )
    loose = project / ".git" / "refs" / "remotes" / "ba\\d" / "factory-artifacts"
    loose.parent.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=project, check=True, capture_output=True, text=True
    ).stdout.strip()
    loose.write_text(head + "\n", encoding="utf-8")
    for interpreter in _INTERPRETERS:
        assert THE_LINE not in _brief(project, interpreter), interpreter


def test_the_config_loops_cap_at_twenty_thousand_lines(tmp_path):
    """3.7: the configuration reader gives up after 20,000 lines, so a
    factory ref that sits behind the cap gives no line (finding
    WR-status-10; the packed-refs twin of this cap is tested above)."""
    project = _clone_with_remote_ref(tmp_path / "fatconfig", packed=False, remote=None)
    config = project / ".git" / "config"
    body = "".join(
        f'[remote "r{index:05d}"]\n\turl = /unused/r{index:05d}.git\n'
        for index in range(20_001)
    )
    config.write_text(config.read_text(encoding="utf-8") + body, encoding="utf-8")
    loose = project / ".git" / "refs" / "remotes" / "r20000" / "factory-artifacts"
    loose.parent.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=project, check=True, capture_output=True, text=True
    ).stdout.strip()
    loose.write_text(head + "\n", encoding="utf-8")
    for interpreter in _INTERPRETERS:
        assert THE_LINE not in _brief(project, interpreter), interpreter
