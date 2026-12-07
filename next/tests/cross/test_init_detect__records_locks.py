"""The cross test over init-detect and records-locks (plan records-locks 4
and 7): after ``init --fresh`` over a remote copy, the push refuses with M4
naming the real ``mount.rc_push_command``; run as written, the next push is
``synced``. A second project with two remotes and none chosen: ``refused``
with M2 (T-REMOTE; init records no remote), its command run as written,
``synced``.

First run on a stack over seam 1 and init-detect: ``init --fresh`` is
init-detect's (``S/cmd_init.py``), and the promise it is read against is
``mount.rc_push_command(remote) -> list[str]`` (wave-1 ORDER.md 6.1 P7) —
the real function is called here, never a stand-in, so the message M4 names
is the product's own command and the run of it proves it (finding
WR-records-locks-5: a fixture stood over the real one, and the message's
command was assembled twice, not run as written)."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import tests.unit.state_fixtures as fx
from tests.unit._repo import set_keys
from vsdd.state import commits
from vsdd.state import mount as mount_module

BRANCH = mount_module.STATE_BRANCH


def _run_written(root: Path, error: str, marker: str, **subs) -> None:
    """Run the command a message names, as written: the text after
    ``marker``, with the placeholders given, through the shell from the
    project root (plan records-locks 3.4; finding WR-records-locks-5)."""
    _, _, tail = error.partition(marker)
    assert tail.strip(), error
    for placeholder, value in subs.items():
        tail = tail.replace(placeholder, value)
    subprocess.run(["sh", "-c", tail.strip()], cwd=str(root), check=True, capture_output=True)


def _init(root: Path, *args: str) -> None:
    """The real init, in process, loudly failing the test on a refusal."""
    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "init", *args],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(root)},
    )
    assert code == 0, err.getvalue()


def _fresh_project(tmp_path: Path, bare: Path, name: str) -> Path:
    """A scratch repository with ``develop`` and one commit, whose ``origin``
    is the given bare remote — a remote copy, never a clone: its own history
    shares nothing with the old state branch until init decides otherwise."""
    root = Path(tmp_path) / name
    root.mkdir(parents=True)
    fx.git(root, "init", "-q", "-b", "develop")
    fx.git(root, "config", "user.email", "factory@example.test")
    fx.git(root, "config", "user.name", "Factory Test")
    (root / "README.md").write_text("# fresh\n", encoding="utf-8")
    fx.git(root, "add", "-A")
    fx.git(root, "commit", "-qm", "initial")
    fx.git(root, "remote", "add", "origin", str(bare))
    return root


def test_fresh_then_push(tmp_path):
    """The real ``init --fresh`` over a remote copy: ``refused`` with M4,
    its command run as written, ``synced``."""
    src = fx.make_project(tmp_path / "orig", remote=True)
    bare = src.parent / "remote.git"
    set_keys(src, "state", push=True)
    assert commits.push(src)["state"] == "synced"
    old_head = fx.git_out(bare, "rev-parse", f"refs/heads/{BRANCH}").strip()

    fresh = _fresh_project(tmp_path, bare, "fresh-clone")
    _init(fresh, "--fresh")
    set_keys(fresh, "state", push=True)

    result = commits.push(fresh)
    assert result["state"] == "refused"
    assert "shares no history with this clone's" in result["error"]
    assert "After vsdd init --fresh, run:" in result["error"]
    # M4 names the product's own set-aside command, P7's, word for word.
    command = [str(part) for part in mount_module.rc_push_command("origin")]
    assert " ".join(command) in result["error"]
    # Nothing changed: the remote keeps the old head, the mount its own.
    assert fx.git_out(bare, "rev-parse", f"refs/heads/{BRANCH}").strip() == old_head

    # The command of M4, run as written — the text after "run: ", from the
    # project root, exactly as the person would: the remote's old branch is
    # set aside, and the next push creates the branch and is synced.
    _run_written(fresh, result["error"], "run: ")
    result = commits.push(fresh)
    assert result["state"] == "synced" and result["pushed"] is True
    head = fx.git_out(fresh / ".factory", "rev-parse", "HEAD").strip()
    assert fx.git_out(bare, "rev-parse", f"refs/heads/{BRANCH}").strip() == head
    # The old branch is parked where P7 leaves it, not destroyed.
    assert fx.git_out(
        bare, "rev-parse", f"refs/heads/{BRANCH}-rc"
    ).strip() == old_head


def test_two_remotes(tmp_path):
    """A project with remotes ``origin`` and ``fork`` and no chosen one:
    ``refused`` with M2 (T-REMOTE; init records no remote), its command run
    as written with a chosen name, ``synced``."""
    root = fx.make_project(tmp_path / "tworem", remote=True)
    set_keys(root, "state", push=True)
    second = tmp_path / "second.git"
    subprocess.run(
        ["git", "init", "-q", "--bare", "-b", "develop", str(second)],
        check=True, capture_output=True, env=fx.git_env(),
    )
    fx.git(root, "remote", "add", "fork", str(second))

    result = commits.push(root)
    assert result["state"] == "refused"
    # WB-team-core-2: the refusal carries branch_remote's own message, the
    # command that corrects the ambiguous status, addressed to the mount.
    assert "has no upstream and 2 remotes" in result["error"]
    assert f"git -C .factory config branch.{BRANCH}.remote <name>" in result["error"]

    # M2's command, run as written, with the person's choice in <name>.
    _run_written(root, result["error"], "run ", **{"<name>": "fork"})
    assert fx.git_out(root, "config", "--get", f"branch.{BRANCH}.remote").strip() == "fork"
    result = commits.push(root)
    assert result["state"] == "synced" and result["pushed"] is True
    assert result["remote"] == "fork"
    head = fx.git_out(root / ".factory", "rev-parse", "HEAD").strip()
    assert fx.git_out(second, "rev-parse", f"refs/heads/{BRANCH}").strip() == head


def test_second_checkout_mounted_by_the_real_init_judges_a_rewind(tmp_path):
    """fix-push-rewind-r2 (W3): a second checkout mounted by the real
    ``vsdd init`` — the mounted head, a tracking ref, no witness and no
    record — answers `rewritten` at two pushes for a remote rewound after
    the mount, the remote staying where the rewind left it, and the first
    clone's push afterwards judges the same rewind: nothing the rewind
    removed is put back unasked."""
    src = fx.make_project(tmp_path / "orig", remote=True)
    bare = src.parent / "remote.git"
    set_keys(src, "state", push=True)
    assert commits.push(src)["state"] == "synced"  # C1
    (src / ".factory" / "notes.json").write_text(
        '{\n  "notes": [ "second" ]\n}\n', encoding="utf-8"
    )
    assert commits.flush(src, "a second state commit")["state"] == "committed"
    assert commits.push(src)["state"] == "synced"  # C2
    ancestor = fx.git_out(src / ".factory", "rev-parse", "HEAD~1").strip()

    # The second checkout: a clone of the project whose origin is the bare
    # remote, mounted by the real init — team use unmeasured, so no record,
    # and the mount writes no witness: the push judges from what it finds.
    second = Path(tmp_path) / "second"
    subprocess.run(
        ["git", "clone", "-q", "--no-local", str(src), str(second)],
        check=True, capture_output=True, env=fx.git_env(),
    )
    fx.git(second, "remote", "set-url", "origin", str(bare))
    _init(second)
    set_keys(second, "state", push=True)
    assert not (second / ".factory" / "local" / "push.json").exists()
    from vsdd.state.clone import clone_read

    assert clone_read(second) is None

    # The remote is rewound after the mount: `rewritten` at two pushes, the
    # remote where the rewind left it, the starting witness kept.
    fx.git(bare, "update-ref", f"refs/heads/{BRANCH}", ancestor)
    for _ in (1, 2):
        result = commits.push(second)
        assert result["state"] == "rewritten", result
        assert result["pushed"] is False
        assert fx.git_out(bare, "rev-parse", f"refs/heads/{BRANCH}").strip() == ancestor
    witness = json.loads(
        (second / ".factory" / "local" / "push.json").read_text(encoding="utf-8")
    )
    assert witness["remote_head"] != ancestor  # not the rewound head
    assert witness["remote_head"] == fx.git_out(
        second / ".factory", "rev-parse", "HEAD"
    ).strip()  # the head the tracking ref named before the first push's fetch

    # The first clone's push afterwards judges the same rewind.
    result = commits.push(src)
    assert result["state"] == "rewritten", result
    assert fx.git_out(bare, "rev-parse", f"refs/heads/{BRANCH}").strip() == ancestor
