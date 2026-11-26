"""``vsdd init``: create, mount, legacy, partial, idempotence and detection
(state-core.md 3.6, decision 3; tested on make_sample_repo.sh -n copies)."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from vsdd.cli import dispatch

SAMPLE_SCRIPT = Path(__file__).resolve().parents[2] / "tests" / "e2e" / "make_sample_repo.sh"
BIN_VSDD = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"


def sample_copy(tmp_path: Path) -> Path:
    dest = tmp_path / "proj"
    proc = subprocess.run(
        ["sh", str(SAMPLE_SCRIPT), "-n", str(dest)], capture_output=True, text=True
    )
    assert proc.returncode == 0, proc.stderr
    return dest


def init(root: Path, *args: str, env=None) -> tuple[int, dict, str]:
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "init", *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ=env if env is not None else {"HOME": str(root.parent)},
    )
    payload = json.loads(out.getvalue()) if out.getvalue().strip() else {}
    return code, payload, err.getvalue()


def test_init_creates_and_mounts(tmp_path):
    root = sample_copy(tmp_path)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True and data["mounted"] is True
    state = root / ".factory"
    assert (state / "factory.toml").is_file()
    assert (state / "notes.json").is_file()
    subprocess.run(["git", "status"], cwd=root, check=True, capture_output=True)
    # The state worktree is mounted on the state branch.
    head = (state / ".git").read_text(encoding="utf-8")
    assert "gitdir:" in head
    # The exclusions exist.
    exclude = (root / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert ".factory/" in exclude and ".worktrees/" in exclude
    # The person's HEAD, index and tree are untouched.
    product = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True
    ).stdout
    assert product.strip() == ""


def test_init_preserves_a_non_utf8_exclude(tmp_path):
    """Plain init (the create path) on a .git/info/exclude that is not UTF-8
    keeps the person's bytes and appends the two exclusion lines once,
    finding WR-init-detect-C2-1: the exclusion step never reads the file as
    empty because its decoding failed."""
    root = sample_copy(tmp_path)
    exclude = root / ".git" / "info" / "exclude"
    own = b"# my own ignores\nsecret-caf\xe9.txt\n*.log\n"
    exclude.write_bytes(own)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), (err, data)
    after = exclude.read_bytes()
    assert after.startswith(own)
    assert after.count(b".factory/") == 1
    assert after.count(b".worktrees/") == 1


def test_init_is_idempotent(tmp_path):
    root = sample_copy(tmp_path)
    code, first, _ = init(root)
    assert code == 0
    before = (root / ".factory" / "factory.toml").read_text(encoding="utf-8")
    code, second, _ = init(root)
    assert (code, second["state"]) == (0, "ready")
    assert second["created"] is False and second["mounted"] is False
    assert (root / ".factory" / "factory.toml").read_text(encoding="utf-8") == before


def test_init_mounts_existing_branch(tmp_path):
    root = sample_copy(tmp_path)
    code, _, err = init(root)
    assert code == 0, err
    subprocess.run(
        ["git", "worktree", "remove", str(root / ".factory"), "--force"],
        cwd=root, check=True, capture_output=True,
    )
    # Local branch exists, no mount: init mounts it.
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True


def test_init_resumes_after_interruption(tmp_path, monkeypatch):
    """Killed between the branch creation and the mount: the next run mounts
    and finishes (finding S3R-state-core-14, the after-the-branch case)."""
    from vsdd.state import cmd_init

    root = sample_copy(tmp_path)
    # Die right after the branch exists, before any mount.
    def killed(root):
        raise RuntimeError("killed after the branch")

    monkeypatch.setattr(cmd_init, "mount_state", killed)
    code, data, err = init(root)
    assert code == 2
    assert "killed after the branch" in err
    assert "factory-artifacts" in subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
    ).stdout
    # The re-run mounts what the dead run created.
    monkeypatch.undo()
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True


def test_init_resumes_after_a_killed_exclusion_step(tmp_path, monkeypatch):
    """Killed between the mount and the exclusions: the next run, finding a
    ready project, still writes them (finding S3R-state-core-2a)."""
    from vsdd.state import cmd_init

    root = sample_copy(tmp_path)

    def killed(root):
        return None  # the step that dies before writing anything

    monkeypatch.setattr(cmd_init, "ensure_excludes", killed)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    monkeypatch.undo()
    exclude = root / ".git" / "info" / "exclude"
    assert ".factory/" not in exclude.read_text(encoding="utf-8")
    # Without the fix, this second run reports ready and never writes them.
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert ".factory/" in exclude.read_text(encoding="utf-8")
    product = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True
    ).stdout
    assert "?? .factory/" not in product


def test_init_finishes_a_worktree_add_killed_halfway(tmp_path):
    """Killed inside 'git worktree add': a registered worktree whose
    directory moved aside no longer wedges the next run (S3R-state-core-2b)."""
    root = sample_copy(tmp_path)
    code, _, err = init(root)
    assert code == 0, err
    # The person moves the half-built state directory aside.
    subprocess.run(["rm", "-rf", str(root / ".factory")], check=True)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert (root / ".factory" / "factory.toml").is_file()


def test_init_accepts_an_interrupted_mount_pointer(tmp_path):
    """A .factory holding only the worktree's own .git pointer is an
    interrupted mount, not junk to move aside (finding S3R-state-core-2b)."""
    root = sample_copy(tmp_path)
    code, _, err = init(root)
    assert code == 0, err
    pointer = (root / ".factory" / ".git").read_text(encoding="utf-8")
    subprocess.run(["rm", "-rf", str(root / ".factory")], check=True)
    (root / ".factory").mkdir()
    (root / ".factory" / ".git").write_text(pointer, encoding="utf-8")
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert (root / ".factory" / "factory.toml").is_file()


def test_init_origin_mount(tmp_path):
    """A fresh clone mounts the state branch from origin (plan: 'local and
    origin'); the local branch exists and tracks it (S3R-state-core-14)."""
    root = sample_copy(tmp_path)
    code, _, err = init(root)
    assert code == 0, err
    bare = tmp_path / "remote.git"
    subprocess.run(
        ["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True
    )
    subprocess.run(["git", "push", "-q", str(bare), "main", "factory-artifacts"], cwd=root, check=True)
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(clone)], check=True, capture_output=True)
    # A clone has no identity of its own: set one, so the test holds wherever
    # no global identity exists (finding S3R-state-core-C1-3).
    for key, value in (("user.email", "factory@example.test"), ("user.name", "Factory Test")):
        subprocess.run(["git", "config", key, value], cwd=clone, check=True)
    code, data, err = init(clone)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True
    # The upstream branch: the local name exists and tracks origin's.
    upstream = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "factory-artifacts@{upstream}"],
        cwd=clone, capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert upstream == "origin/factory-artifacts"


def test_init_concurrent_creation_keeps_the_first_branch(tmp_path):
    """A second init losing the create race mounts the winner instead of
    silently replacing the state branch (finding S3R-state-core-3)."""
    from vsdd.state.cmd_init import _create_branch
    from vsdd.state.detection import render_config

    root = sample_copy(tmp_path)
    text, _, _ = render_config(root)
    assert _create_branch(root, text) is True
    first = subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False
    second = subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()
    assert second == first  # not replaced


def test_create_branch_twice_keeps_the_first_commit(tmp_path):
    """The second _create_branch loses the update-ref (an empty old value) and
    reports False with the tip unchanged: the loser of the race never replaces
    the winner's commit (finding S3R-state-core-3, exercised directly)."""
    from vsdd.state.cmd_init import _create_branch
    from vsdd.state.detection import render_config

    root = sample_copy(tmp_path)
    text, _, _ = render_config(root)
    assert _create_branch(root, text) is True
    first = subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()
    assert _create_branch(root, text) is False
    second = subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()
    assert second == first


def test_init_losing_a_concurrent_create_mounts_the_winner(tmp_path, monkeypatch):
    """Init whose own update-ref raced away takes the losing path: it mounts
    the winner's branch and reports created=False (finding
    S3R-state-core-3, the path inside init)."""
    from vsdd.state import cmd_init

    root = sample_copy(tmp_path)
    real_create = cmd_init._create_branch

    def losing_create(root, text):
        real_create(root, text)  # the branch lands as the winner wrote it
        return False  # this run's update-ref lost the race

    monkeypatch.setattr(cmd_init, "_create_branch", losing_create)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True
    assert (root / ".factory" / "factory.toml").is_file()


def test_init_refuses_a_non_empty_state_directory_without_leaving_a_branch(tmp_path):
    """Neither `none` nor `unmounted` creates the branch before refusing a
    non-empty .factory (finding S3R-state-core-4)."""
    for planted in ("junk.txt", "nested/junk.txt"):
        root = sample_copy(tmp_path / planted.replace("/", "_"))
        state = root / ".factory"
        (state / "nested").mkdir(parents=True)
        (state / "junk.txt").write_text("not state\n", encoding="utf-8")
        code, data, err = init(root)
        assert code == 2, err
        assert "move it aside" in err
        branches = subprocess.run(
            ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
        ).stdout
        assert "factory-artifacts" not in branches, planted


def test_init_refuses_a_plain_file_state_directory_without_leaving_a_branch(tmp_path):
    """A plain file at .factory is refused before anything is created: the
    old order died in `worktree add` with the branch already made
    (finding S3R-state-core-C1-4, the S3R-4 failure)."""
    root = sample_copy(tmp_path)
    (root / ".factory").write_text("not a directory\n", encoding="utf-8")
    code, data, err = init(root)
    assert code == 2, err
    assert "move it aside" in err
    branches = subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
    ).stdout
    assert "factory-artifacts" not in branches
    assert (root / ".factory").is_file()  # the person's file is untouched


def test_init_refuses_a_nested_repository_and_leaves_it_whole(tmp_path):
    """A .factory that is a repository of its own (its one file deleted, only
    .git left) is data, not an interrupted mount: init refuses and its history
    survives (finding S3R-state-core-C1-1)."""
    root = sample_copy(tmp_path)
    nested = root / ".factory"
    nested.mkdir()
    subprocess.run(["git", "init", "-q", str(nested)], check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "factory@example.test"], cwd=nested, check=True
    )
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=nested, check=True)
    (nested / "precious.md").write_text("# history\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=nested, check=True)
    subprocess.run(["git", "commit", "-qm", "precious"], cwd=nested, check=True)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=nested, check=True, capture_output=True, text=True
    ).stdout.strip()
    # The repro: the worktree's one file is deleted, so only .git remains.
    (nested / "precious.md").unlink()
    code, data, err = init(root)
    assert code == 2, err
    assert "move it aside" in err
    # The nested repository survived with its history.
    assert (nested / ".git").is_dir()
    assert head == subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=nested, check=True, capture_output=True, text=True
    ).stdout.strip()
    branches = subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
    ).stdout
    assert "factory-artifacts" not in branches


def test_init_reports_an_unmounted_legacy_branch_without_mounting(tmp_path):
    """A legacy branch (STATE.md on factory-artifacts) is reported: nothing is
    mounted and next holds the import commands (finding S3R-state-core-5)."""
    root = sample_copy(tmp_path)
    # Build a state branch holding only STATE.md, as the 0.x importer would.
    subprocess.run(
        ["git", "checkout", "-q", "--orphan", "factory-artifacts"], cwd=root, check=True
    )
    (root / "STATE.md").write_text("# pre-1.0 state\n", encoding="utf-8")
    subprocess.run(["git", "add", "STATE.md"], cwd=root, check=True)
    subprocess.run(
        ["git", "commit", "-qm", "legacy"], cwd=root, check=True, capture_output=True
    )
    subprocess.run(["git", "checkout", "-q", "main"], cwd=root, check=True)
    code, data, err = init(root)
    assert (code, data["state"]) == (1, "legacy"), err
    assert data["mounted"] is False
    assert not (root / ".factory").exists()
    assert any("import" in step for step in data["next"])
    assert any("dry-run" in step for step in data["next"])


def test_init_auto_allow_default_off(tmp_path):
    root = sample_copy(tmp_path)
    code, data, err = init(root)
    assert code == 0, err
    cfg = config_of(root)
    scope = cfg["hooks"]["rules"].get("auto-allow", {}).get("scope")
    assert scope == "off"


def config_of(root: Path) -> dict:
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "config", "--json"],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": str(root.parent)},
    )
    assert code == 0, err.getvalue()
    return json.loads(out.getvalue())["config"]


def test_init_legacy_converts_nothing(tmp_path):
    root = sample_copy(tmp_path)
    state = root / ".factory"
    state.mkdir()
    (state / "STATE.md").write_text("# pre-1.0 state\n", encoding="utf-8")
    code, data, err = init(root)
    assert (code, data["state"]) == (1, "legacy"), err
    assert data["created"] is False and data["mounted"] is False
    assert any("import" in step for step in data["next"])
    assert (state / "STATE.md").is_file()
    assert not (state / "factory.toml").exists()


def test_init_partial_refuses(tmp_path):
    # SL1-27 + plan 3.6: a plain .factory/ holding a factory.toml is
    # `partial`; init exits 1 with the repair named in next.
    root = sample_copy(tmp_path)
    state = root / ".factory"
    state.mkdir()
    (state / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    code, data, err = init(root)
    assert code == 1
    assert data["state"] == "partial"
    assert any("/vsdd-factory:status --fix" in step for step in data["next"])
    assert data["mounted"] is False
    assert not (root / ".factory" / "factory.toml").exists() or (root / ".factory" / "factory.toml").read_text(encoding="utf-8") == "schema = 1\n"


def test_init_not_a_repository_exits_2(tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    code, data, err = init(plain)
    assert code == 2 and "not a git repository" in err


def test_init_detection(tmp_path):
    root = sample_copy(tmp_path)
    code, data, err = init(root)
    assert code == 0, err
    detected = data["detected"]
    assert detected["project.name"]
    assert detected["delivery.mode"] == "local"  # the copy has no remote
    assert "README.md" in detected["paths.docs"]
    assert "CLAUDE.md" in detected["paths.docs"]  # finding VSA-17
    cfg = config_of(root)
    assert "CLAUDE.md" in cfg["paths"]["docs"]
    assert cfg["delivery"]["mode"] == "local"
    # The detected release branch is the protected one (S3R-state-core-23).
    assert cfg["branches"]["release"] == detected["branches.release"]
    assert cfg["branches"]["protected"] == [cfg["branches"]["release"]]
    # Commands stay empty and are listed in undetected.
    assert cfg["commands"]["test"] == ""
    assert data["undetected"] and all(u.startswith("commands.") for u in data["undetected"])


def test_init_detection_protects_a_master_only_repository(tmp_path):
    """A repository releasing from master is protected at master: the SPECS
    default ['main'] equals the sample's detected release branch, so only a
    non-main release can fail without the derivation (finding
    S3R-state-core-23)."""
    root = tmp_path / "masterly"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "master", str(root)], check=True)
    subprocess.run(
        ["git", "config", "user.email", "factory@example.test"], cwd=root, check=True
    )
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=root, check=True)
    (root / "README.md").write_text("# masterly\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", "x"], cwd=root, check=True)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["detected"]["branches.release"] == "master"
    assert data["detected"]["branches.protected"] == ["master"]
    cfg = config_of(root)
    assert cfg["branches"]["release"] == "master"
    assert cfg["branches"]["protected"] == ["master"]


def test_init_through_bin_vsdd(tmp_path):
    root = sample_copy(tmp_path)
    # uv's and the interpreter's directories ride on the PATH: the test must
    # not depend on where uv is installed or on a .venv in the working
    # directory, and uv must find a Python 3.11+ even in the Linux
    # ~/.local/bin layout, where it lives apart from every interpreter
    # (S3R-state-core-28).
    path_parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in path_parts:
                path_parts.insert(0, parent)
    proc = subprocess.run(
        [str(BIN_VSDD), "-C", str(root), "init", "--json"],
        capture_output=True,
        text=True,
        env={"PATH": ":".join(path_parts), "HOME": str(root)},
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert (payload["ok"], payload["state"]) == (True, "ready")


# ---------------------------------------------------------------------------
# The widening's init-detect unit: where the identity is asked, the refusal
# of a second state branch, and the first-run loader's promise (plan 7).


def _drop_identity(root: Path) -> None:
    for key in ("user.email", "user.name"):
        subprocess.run(
            ["git", "config", "--unset", key], cwd=root, capture_output=True, check=False
        )


def _state_branch_plumbed(root: Path) -> str:
    """The state branch as _create_branch builds it, without running init."""
    from vsdd.state.cmd_init import _create_branch
    from vsdd.state.detection import render_config

    text, _, _ = render_config(root, "off")
    assert _create_branch(root, text) is True
    return subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip()


def _without_global_identity(monkeypatch) -> None:
    """Blind every git identity but the repository's own (gitrun reads the
    real environment, so the machine's global config would leak in)."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", "/dev/null")


def test_ready_no_identity(tmp_path, monkeypatch):
    """i:ready_no_identity (S3B-state-core-4, part 1): the ready path writes
    nothing and asks for no git identity."""
    _without_global_identity(monkeypatch)
    root = sample_copy(tmp_path)
    code, _, err = init(root)
    assert code == 0, err
    _drop_identity(root)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is False


def test_report_no_identity(tmp_path, monkeypatch):
    """i:report_no_identity (part 2): reporting legacy asks for no identity."""
    _without_global_identity(monkeypatch)
    root = sample_copy(tmp_path)
    state = root / ".factory"
    state.mkdir()
    (state / "STATE.md").write_text("# pre-1.0 state\n", encoding="utf-8")
    _drop_identity(root)
    code, data, err = init(root)
    assert (code, data["state"]) == (1, "legacy"), err
    assert data["mounted"] is False


def test_report_no_identity_partial(tmp_path, monkeypatch):
    """Part 2's partial sibling (the finding on the uncovered path): telling
    a project it is partial asks for no git identity either."""
    _without_global_identity(monkeypatch)
    root = sample_copy(tmp_path)
    state = root / ".factory"
    state.mkdir()
    (state / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    _drop_identity(root)
    code, data, err = init(root)
    assert (code, data["state"]) == (1, "partial"), err
    assert data["created"] is False and data["mounted"] is False
    assert any("status --fix" in step for step in data["next"])


def test_mount_no_identity(tmp_path, monkeypatch):
    """i:mount_no_identity (part 3): mounting an existing branch asks for no
    identity; only creating does."""
    _without_global_identity(monkeypatch)
    root = sample_copy(tmp_path)
    code, _, err = init(root)
    assert code == 0, err
    subprocess.run(
        ["git", "worktree", "remove", str(root / ".factory")],
        cwd=root, check=True, capture_output=True,
    )
    _drop_identity(root)
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True


def test_create_no_identity(tmp_path, monkeypatch):
    """i:create_no_identity (part 4, K13): creating refuses before anything
    is written; after the remedy — configuring the identity — it creates."""
    _without_global_identity(monkeypatch)
    root = sample_copy(tmp_path)
    _drop_identity(root)
    code, data, err = init(root)
    assert code == 2, err
    assert "git has no identity" in err and "user.email" in err
    branches = subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
    ).stdout
    assert "factory-artifacts" not in branches  # no branch was written
    # K13: run the remedy in the message, then it creates.
    subprocess.run(
        ["git", "config", "user.email", "factory@example.test"],
        cwd=root, check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Factory Test"], cwd=root, check=True, capture_output=True
    )
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True


def test_other_remote(tmp_path):
    """i:other_remote (K13, D8): a remote other than origin holding the state
    branch refuses to create; first with the remote named origin it mounts;
    after the message's rename it mounts; --fresh creates."""
    root = sample_copy(tmp_path)
    commit_id = _state_branch_plumbed(root)
    bare = tmp_path / "team.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "team", str(bare)], cwd=root, check=True, capture_output=True
    )
    subprocess.run(["git", "push", "-q", "team", "factory-artifacts"], cwd=root, check=True)
    subprocess.run(
        ["git", "update-ref", "-d", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True,
    )
    # The refusal: no branch is created, the message names the rename.
    code, data, err = init(root)
    assert code == 2, err
    assert "the state branch is on the remote team, not on origin" in err
    assert "git remote rename team origin" in err
    assert "vsdd init --fresh" in err
    assert "factory-artifacts" not in subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
    ).stdout
    # First with the remote named origin — the rename of the message — it
    # mounts without a refusal.
    subprocess.run(
        ["git", "remote", "rename", "team", "origin"], cwd=root, check=True, capture_output=True
    )
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is False and data["mounted"] is True
    assert subprocess.run(
        ["git", "rev-parse", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.strip() == commit_id
    # --fresh creates instead of mounting the old branch.
    code, data, err = init(root, "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True
    assert data["renamed"] == "factory-artifacts-rc"


def test_other_remote_remedy_with_origin_present(tmp_path):
    """R2's rename remedy needs a free name (the finding on `remote origin
    already exists`): with an `origin` that holds no state branch the message
    names --fresh only, and that remedy works (K13)."""
    root = sample_copy(tmp_path)
    _state_branch_plumbed(root)
    bare = tmp_path / "team.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(["git", "remote", "add", "team", str(bare)], cwd=root, check=True,
                   capture_output=True)
    subprocess.run(["git", "push", "-q", "team", "factory-artifacts"], cwd=root, check=True)
    subprocess.run(
        ["git", "update-ref", "-d", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True,
    )
    # An origin that exists and holds no state branch.
    other = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(other)], check=True, capture_output=True)
    subprocess.run(["git", "remote", "add", "origin", str(other)], cwd=root, check=True,
                   capture_output=True)
    code, data, err = init(root)
    assert code == 2, err
    assert "the state branch is on the remote team, not on origin" in err
    # The rename would fail with `remote origin already exists`: not named.
    assert "rename team origin" not in err
    assert "vsdd init --fresh" in err
    # K13: the printed remedy runs and creates.
    code, data, err = init(root, "--fresh")
    assert (code, data["state"]) == (0, "ready"), err
    assert data["created"] is True


def test_other_remote_listing_blind_names_fresh_alone(tmp_path, monkeypatch):
    """i:other_remote, the listing fallback: when the `git remote` listing of
    the remedy check fails, R2 does not derive a rename remedy from nothing —
    it names `vsdd init --fresh` alone (the finding on check=False, which
    turned a failing listing into an empty one and the rename remedy)."""
    from vsdd.state import cmd_init

    root = sample_copy(tmp_path)
    _state_branch_plumbed(root)
    bare = tmp_path / "team.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "team", str(bare)], cwd=root, check=True, capture_output=True
    )
    subprocess.run(["git", "push", "-q", "team", "factory-artifacts"], cwd=root, check=True)
    subprocess.run(
        ["git", "update-ref", "-d", "refs/heads/factory-artifacts"],
        cwd=root, check=True, capture_output=True,
    )
    # The listing fails as a subprocess (exit 128 in a directory that is no
    # repository), so check=False swallows it and check=True raises — the
    # difference the finding turns on.
    nowhere = tmp_path / "not-a-repo"
    nowhere.mkdir()
    real_git = cmd_init.git

    def failing_remote_listing(cwd, *args, **kwargs):
        if args and args[0] == "remote":
            return real_git(nowhere, *args, **kwargs)
        return real_git(cwd, *args, **kwargs)

    monkeypatch.setattr(cmd_init, "git", failing_remote_listing)
    code, data, err = init(root)
    assert code == 2, err
    assert "the state branch is on the remote team, not on origin" in err
    # The remotes were listed once (the holders came from somewhere): this is
    # the remedy fallback, not a refused listing.
    assert "cannot list the remotes" not in err
    assert "git remote rename" not in err
    assert "vsdd init --fresh" in err


def test_remotes_blind(tmp_path, monkeypatch):
    """i:remotes_blind (5.1 row 10): git failing around the remotes in the
    create branch is a refusal, never a silent 'no remote'."""
    from vsdd.state import mount
    from vsdd.state.gitrun import GitError

    root = sample_copy(tmp_path)

    def blind(cwd, *args, **kwargs):
        if args and args[0] == "remote":
            raise GitError("git remote exploded", 1, "exploded")
        return git_calls(cwd, *args, **kwargs)

    git_calls = mount.git
    monkeypatch.setattr(mount, "git", blind)
    code, data, err = init(root)
    assert code == 2, err
    assert "cannot list the remotes" in err
    branches = subprocess.run(
        ["git", "for-each-ref", "refs/heads"], cwd=root, capture_output=True, text=True
    ).stdout
    assert "factory-artifacts" not in branches


def test_sample_clean(tmp_path, monkeypatch):
    """i:sample_clean: the first-run loader's promise — the checkout is clean
    after init, and a trial that really runs leaves nothing behind
    (step-6/first-run.md 3.1; the finding on the trial-less sample)."""
    root = sample_copy(tmp_path)
    # A buildable marker and a quiet stand-in make, so one trial really runs
    # on the sample: cleanliness is proved where trials happened.
    stub = tmp_path / "bin"
    stub.mkdir()
    make = stub / "make"
    make.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    make.chmod(0o755)
    (root / "Makefile").write_text("build:\n\ttrue\n", encoding="utf-8")
    subprocess.run(["git", "add", "Makefile"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "a makefile"], cwd=root, check=True,
                   capture_output=True)
    monkeypatch.setenv("PATH", f"{stub}{os.pathsep}{os.environ.get('PATH', '')}")
    code, data, err = init(root)
    assert (code, data["state"]) == (0, "ready"), err
    assert [(t["key"], t["command"]) for t in data["trials"]] == [
        ("commands.build", "make build"),
    ], data["trials"]
    assert data["trials"][0]["started"] is True
    product = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True
    ).stdout
    assert product.strip() == ""  # no log or debris under the project root
