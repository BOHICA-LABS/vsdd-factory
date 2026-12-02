"""``vsdd init`` joining a team: the keys, the notice, the join, the
refusals and the kill points (plan 3.6, 5.1, 5.2; T-JOIN). The rows run as
an agent runs them: no terminal, a caller marker (plan 1.4, finding
WR-team-core-10)."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess

from tests.unit._fresh_repo import cli, launcher
from tests.unit._team_repo import (
    IDENTITY_EMAIL,
    IDENTITY_NAME,
    no_person_environment,  # noqa: F401 - autouse, finding WR-team-core-6
    team,
)
from vsdd.state import clone as clone_store
from vsdd.state.cmd_init import _NOTICE_OFF
from vsdd.state.gitrun import git

F = "factory-artifacts"


def agent_cli(root, *args):
    """One ``init`` row as the agent runs it (plan 1.4): no terminal, a
    caller marker."""
    return cli(root, *args, tty=False, caller="agent-test")


def _bare(tmp_path, name):
    bare = tmp_path / f"{name}.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    return bare


def _with_second_remote(built, name="pool"):
    """A clone whose two remotes both hold the state branch."""
    pool = _bare(built.clone.parent, name)
    git(built.clone, "remote", "add", name, str(pool))
    head = git(built.clone, "rev-parse", f"refs/remotes/{built.remote}/{F}")
    git(built.clone, "update-ref", f"refs/remotes/{name}/{F}", head)
    return pool


def _record_of(root):
    return clone_store.clone_read(root)


def _joined(built, *args):
    code, data, err = agent_cli(built.clone, "init", "--auto-allow", "off", *args)
    return code, data, err


def _second_clone(built, name="second", *, shallow=False):
    """One more clone of the same origin, with the identity configured."""
    target = built.clone.parent / name
    args = ["git", "clone", "-q", "-o", built.remote]
    if shallow:
        args += ["--depth", "1", "--no-single-branch", "--no-local"]
    subprocess.run([*args, built.url, str(target)], check=True, capture_output=True)
    git(target, "config", "user.email", IDENTITY_EMAIL)
    git(target, "config", "user.name", IDENTITY_NAME)
    return target


def _integration_of(built):
    """The integration branch of the team's state, as the join reads it."""
    from vsdd.config import loads

    text = git(built.clone, "show", f"refs/remotes/{built.remote}/{F}:factory.toml")
    return loads(text).data["branches"]["integration"]


class TestKeys:
    def test_created_path_carries_the_keys(self, tmp_path):
        root = tmp_path / "proj"
        root.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True,
                       capture_output=True)
        git(root, "config", "user.email", "factory@example.test")
        git(root, "config", "user.name", "Factory Test")
        (root / "README.md").write_text("# x\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "initial")
        code, data, err = agent_cli(root, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        assert data["notice"] == ""
        assert data["remotes"] == []
        assert data["team"] == {
            "use": "", "joined": False, "remote": "", "label": "", "clone": ""
        }

    def test_ready_path_carries_the_keys(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        code, data, err = agent_cli(built.clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        assert data["team"]["use"] == ""
        assert data["notice"] == ""

    def test_joined_keys_and_types(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _joined(built, "--label", "ada laptop")
        assert (code, data["state"]) == (0, "ready"), err
        assert data["team"]["use"] == "on"
        assert data["team"]["joined"] is True
        assert data["team"]["remote"] == "shared"
        assert data["team"]["label"] == "ada laptop"
        assert len(data["team"]["clone"]) == 16
        int(data["team"]["clone"], 16)

    def test_several_holders_exit_1(self, tmp_path):
        built = team(tmp_path, enabled=False)
        _with_second_remote(built)
        code, data, err = _joined(built)
        assert code == 1
        assert data["ok"] is False
        assert data["state"] == "unmounted"
        assert data["remotes"] == ["pool", "shared"]
        for line in data["next"]:
            assert line.startswith("vsdd init --remote ")

    def test_refusals_carry_the_error_only(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = _joined(built, "--label", "x" * 41)
        assert code == 2
        assert data == {}  # a refusal prints the error object, no keys
        assert "a label is 1 to 40 characters" in err


class TestNotice:
    def test_ready_notice_no_record_upstream_shared(self, tmp_path):
        built = team(tmp_path, enabled=False)
        assert not (built.clone / ".factory").exists()
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert data["notice"] == _NOTICE_OFF
        assert data["team"]["use"] == "off"
        assert data["team"]["remote"] == "shared"
        assert data["team"]["joined"] is False
        assert _record_of(built.clone) is None  # no record while team use is off
        assert git(built.clone, "config", "branch.factory-artifacts.remote") == "shared"

    def test_the_notice_names_the_clone_that_has_the_project(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = _joined(built)
        assert "the clone that has the project" in data["notice"]
        for token in ("[team]", "enabled", "config set"):
            assert token not in data["notice"], token


class TestJoin:
    def test_join_writes_the_record(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _joined(built, "--label", "ada laptop")
        assert (code, data["state"]) == (0, "ready"), err
        record = _record_of(built.clone)
        assert record is not None
        assert record["how"] == "joined"
        assert record["label"] == "ada laptop"
        assert record["sync"]["state"] == "never"
        mount_head = git(built.clone / ".factory", "rev-parse", "HEAD").strip()
        assert record["sync"]["remote_head"] == mount_head
        assert data["team"]["clone"] == record["id"]
        assert git(built.clone, "config", "branch.factory-artifacts.remote") == "shared"

    def test_join_default_label_is_the_host_name(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        record = _record_of(built.clone)
        assert record["label"] == clone_store.default_label()

    def test_join_through_the_launcher(self, tmp_path):
        built = team(tmp_path, enabled=True)
        done = launcher(
            built.clone,
            "init",
            "--auto-allow",
            "off",
            "--label",
            "ada laptop",
            env={"VSDD_CALLER": "agent-test"},  # the rows run as an agent (1.4)
        )
        assert done.returncode == 0, done.stderr
        record = _record_of(built.clone)
        assert record is not None and record["label"] == "ada laptop"

    def test_join_runs_no_network_write(self, tmp_path):
        built = team(tmp_path, enabled=True)
        before = git(built.origin, "rev-parse", F)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert git(built.origin, "rev-parse", F) == before  # the join fetches nothing


class TestTwoRemotes:
    def test_two_holders_mount_nothing_until_named(self, tmp_path):
        built = team(tmp_path, enabled=False)
        _with_second_remote(built)
        assert not (built.clone / ".factory").exists()
        code, data, err = _joined(built)
        assert code == 1, err
        assert data["state"] == "unmounted"
        assert not (built.clone / ".factory").exists()
        assert _record_of(built.clone) is None
        assert git(built.clone, "show-ref", "--verify", f"refs/heads/{F}",
                   check=False).strip() == ""  # no local F either
        # K13: the first `next` line, run: ready.
        first = data["next"][0]
        assert first == "vsdd init --remote pool" or first == "vsdd init --remote shared"
        name = first.rsplit(" ", 1)[1]
        code, data, err = _joined(built, "--remote", name)
        assert (code, data["state"]) == (0, "ready"), err
        assert data["team"]["remote"] == name

    def test_one_remote_with_a_slashed_name_mounts(self, tmp_path):
        built = team(tmp_path, enabled=False, remote="team/up")
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert data["team"]["remote"] == "team/up"
        assert git(built.clone, "config", "branch.factory-artifacts.remote") == "team/up"


class TestOptions:
    def test_label_of_41_characters(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = _joined(built, "--label", "x" * 41)
        assert code == 2
        assert "a label is 1 to 40 characters" in err
        assert not (built.clone / ".factory").exists()
        # The remedy: a label of 40 works.
        code, data, err = _joined(built, "--label", "x" * 40)
        assert (code, data["state"]) == (0, "ready"), err

    def test_remote_naming_no_holder(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = _joined(built, "--remote", "elsewhere")
        assert code == 2
        assert "elsewhere holds no state branch" in err
        assert "the remotes that do: shared" in err
        code, data, err = _joined(built, "--remote", "shared")  # the remedy
        assert (code, data["state"]) == (0, "ready"), err

    def test_remote_with_a_local_branch(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        # A local state branch exists now: --remote chooses nothing here.
        code, data, err = _joined(built, "--remote", "shared")
        assert code == 2
        assert "run it again without --remote" in err

    def test_remote_with_fresh(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = agent_cli(built.clone, "init", "--auto-allow", "off",
                              "--fresh", "--remote", "shared")
        assert code == 2
        assert "run it again without --remote" in err
        # M2's remedy, run: the same join without the option, mounted.
        code, data, err = agent_cli(built.clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err


class TestRefusals:
    def test_plugin_floor_refuses_then_joins(self, tmp_path):
        built = team(tmp_path, enabled=True, min_plugin="9.0.0")
        code, data, err = _joined(built)
        assert code == 2, err
        assert "plugin-floor" in err or "plugin-floor" in str(data)
        assert "older than team.min_plugin" in str(err) + str(data)
        assert not (built.clone / ".factory").exists()
        assert _record_of(built.clone) is None
        # The remedy: the floor corrected in the team's state, fetched here.
        set_keys_commit_push(built.origin, "team", enabled=True, min_plugin="")
        git(built.clone, "fetch", "shared")
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(built.clone) is not None

    def test_identity_refuses_then_joins(self, tmp_path, monkeypatch):
        empty = tmp_path / "empty-global"
        empty.touch()
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
        built = team(tmp_path, enabled=True)
        git(built.clone, "config", "--unset", "user.name")
        git(built.clone, "config", "--unset", "user.email")
        code, data, err = _joined(built)
        assert code == 2, err
        assert "identity" in str(err) + str(data)
        assert "git config user.name" in str(err) + str(data)
        assert not (built.clone / ".factory").exists()
        git(built.clone, "config", "user.name", "Factory Test")  # the remedy
        git(built.clone, "config", "user.email", "factory@example.test")
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err

    def test_listing_refuses_when_the_remote_lost_the_branch(self, tmp_path):
        built = team(tmp_path, enabled=True)
        # The branch is gone on the repository the clone clones from; the
        # clone's tracking ref is stale, which is exactly the join's
        # situation (it fetches nothing).
        head = git(built.origin, "rev-parse", F)
        git(built.origin, "update-ref", "-d", f"refs/heads/{F}")
        code, data, err = _joined(built)
        assert code == 2, err
        assert "holds no" in str(err) + str(data)
        assert not (built.clone / ".factory").exists()
        assert _record_of(built.clone) is None
        # The remedy: the branch is on the remote again, and the join runs.
        git(built.origin, "update-ref", f"refs/heads/{F}", head)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(built.clone) is not None

    def test_listing_unmeasured_names_the_remedy_then_joins(self, tmp_path):
        """The listing's git fault is unmeasured with git's own line and the
        P4 remedy — not the repr of the exception (finding WR-team-core-1)."""
        built = team(tmp_path, enabled=True)
        url = built.url
        git(built.clone, "remote", "set-url", "shared", str(tmp_path / "not-a-repo.git"))
        code, data, err = _joined(built)
        assert code == 2, err
        assert "restore the network or the credential and run it again" in err
        assert "GitError" not in err
        assert not (built.clone / ".factory").exists()
        assert _record_of(built.clone) is None
        # The remedy: the remote's address set back, the join runs.
        git(built.clone, "remote", "set-url", "shared", url)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(built.clone) is not None


class TestRefusalLines:
    """One case per preflight line, each joined first without the cause,
    then refused with nothing left behind, then the remedy run and joined
    (plan 1.4; finding WR-team-core-4)."""

    def _refused(self, clone, needle):
        code, data, err = agent_cli(clone, "init", "--auto-allow", "off")
        assert code == 2, err
        assert needle in err
        assert not (clone / ".factory").exists()
        assert _record_of(clone) is None
        assert git(clone, "show-ref", "--verify", f"refs/heads/{F}", check=False).strip() == ""

    def test_git_floor_refuses_then_joins(self, tmp_path, monkeypatch):
        built = team(tmp_path, enabled=True)
        # Joined first without the cause: the control clone is ready.
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        # The cause: a stand-in git that is too old, forwarding everything.
        real = shutil.which("git")
        bin_dir = tmp_path / "old-git"
        bin_dir.mkdir()
        stand_in = bin_dir / "git"
        stand_in.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "--version" ]; then echo "git version 2.33.8"; exit 0; fi\n'
            f"exec {shlex.quote(real)} \"$@\"\n",
            encoding="utf-8",
        )
        stand_in.chmod(0o755)
        clone = _second_clone(built)
        monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        self._refused(clone, "git-floor")
        monkeypatch.undo()
        code, data, err = agent_cli(clone, "init", "--auto-allow", "off")  # the remedy: real git
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(clone) is not None

    def test_shallow_refuses_then_joins(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _joined(built)  # joined first without the cause
        assert (code, data["state"]) == (0, "ready"), err
        clone = _second_clone(built, "shallow-clone", shallow=True)
        assert git(clone, "rev-parse", "--is-shallow-repository").strip() == "true"
        code, data, err = agent_cli(clone, "init", "--auto-allow", "off")
        assert code == 2, err
        assert "shallow" in err and "unshallow" in err
        assert not (clone / ".factory").exists()
        assert _record_of(clone) is None
        git(clone, "fetch", "--unshallow", built.remote)  # the remedy (T4)
        code, data, err = agent_cli(clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(clone) is not None

    def test_upstream_target_refuses_then_joins(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _joined(built)  # joined first without the cause
        assert (code, data["state"]) == (0, "ready"), err
        clone = _second_clone(built, "no-upstream")
        integration = _integration_of(built)
        _bare(built.clone.parent, "pool")
        git(clone, "remote", "add", "pool", str(built.clone.parent / "pool.git"))
        git(clone, "config", "--unset", f"branch.{integration}.remote")
        git(clone, "config", "--unset", f"branch.{integration}.merge")
        code, data, err = agent_cli(clone, "init", "--auto-allow", "off")
        assert code == 2, err
        assert "upstream-target" in err
        assert not (clone / ".factory").exists()
        assert _record_of(clone) is None
        # The remedy, as the refusal's message gives it: the keys set.
        git(clone, "config", f"branch.{integration}.remote", built.remote)
        git(clone, "config", f"branch.{integration}.merge", f"refs/heads/{integration}")
        code, data, err = agent_cli(clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(clone) is not None


def set_keys_commit_push(root, section, **values):
    from tests.unit._repo import set_keys as _set

    _set(root, section, **values)
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: the team's file")
    git(root / ".factory", "push", "-q", "origin", F)


class TestUnreadable:
    def test_a_remote_file_that_does_not_load_mounts_with_the_notice(self, tmp_path):
        built = team(tmp_path, enabled=True)
        # Break the team's factory.toml and share the breakage.
        mount = built.origin / ".factory"
        (mount / "factory.toml").write_text("schema = 1\n[team\nbroken", encoding="utf-8")
        git(mount, "add", "-A")
        git(mount, "commit", "-qm", "vsdd test: broken")
        git(mount, "push", "-q", "origin", F)
        git(built.clone, "fetch", built.remote)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert data["team"]["use"] == "unmeasured"
        assert "does not load" in data["notice"]
        assert _record_of(built.clone) is None  # no record when unmeasured

    def test_an_unknown_schema_is_unmeasured_too(self, tmp_path):
        built = team(tmp_path, enabled=True)
        mount = built.origin / ".factory"
        (mount / "factory.toml").write_text("schema = 99\n[team]\nenabled = true\n",
                                            encoding="utf-8")
        git(mount, "add", "-A")
        git(mount, "commit", "-qm", "vsdd test: future schema")
        git(mount, "push", "-q", "origin", F)
        git(built.clone, "fetch", built.remote)
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert data["team"]["use"] == "unmeasured"
        assert _record_of(built.clone) is None


class TestBlind:
    def test_a_blind_listing_refuses_and_writes_nothing(self, tmp_path, monkeypatch):
        from vsdd.state import cmd_init
        from vsdd.state.gitrun import GitError

        built = team(tmp_path, enabled=True)

        def blind(root, *args, **kwargs):
            raise GitError("git remote exited 128", 128, "git remote exited 128")

        monkeypatch.setattr(cmd_init, "state_remotes", blind)
        code, data, err = _joined(built)
        assert code == 2, err
        assert "cannot list the remotes" in err
        assert not (built.clone / ".factory").exists()
        assert _record_of(built.clone) is None
        assert git(built.clone, "show-ref", "--verify", f"refs/heads/{F}",
                   check=False).strip() == ""


class TestKills:
    def test_a_concurrent_join_that_lost_the_race_refuses_and_reruns(self, tmp_path, monkeypatch):
        """Two joins in one clone: the loser's ``track_remote`` finds the
        branch there and refuses with the rerun advice, never an internal
        error (T2; finding WR-team-core-12)."""
        from vsdd.state import cmd_init
        from vsdd.state.gitrun import GitError

        built = team(tmp_path, enabled=True)
        original = cmd_init.track_remote

        def losing_track(root, remote):
            git(root, "branch", "--track", F, f"{remote}/{F}")  # the winner
            raise GitError(
                "git branch --track exited 128", 128,
                f"fatal: a branch named '{F}' already exists",
            )

        monkeypatch.setattr(cmd_init, "track_remote", losing_track)
        code, data, err = _joined(built)
        assert code == 2, err
        assert "run vsdd init again" in err
        assert "internal error" not in err
        monkeypatch.setattr(cmd_init, "track_remote", original)
        # The loser's next run mounts the branch the winner made; the record
        # stays the sync's (D6, as after any kill past the mount's start).
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(built.clone) is None

    def test_kill_inside_the_mount_then_the_record(self, tmp_path, monkeypatch):
        from vsdd.state import cmd_init

        built = team(tmp_path, enabled=True)
        original = cmd_init.mount_state

        def raise_once(*args, **kwargs):
            raise RuntimeError("killed at the mount")

        monkeypatch.setattr(cmd_init, "mount_state", raise_once)
        code, data, err = _joined(built)
        assert code == 2, err
        monkeypatch.setattr(cmd_init, "mount_state", original)
        # The next run mounts the local branch as built; no join (D6).
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(built.clone) is None  # init finishes no join
        assert git(built.clone, "show-ref", "--verify", f"refs/heads/{F}",
                   check=False).strip() != ""

    def test_kill_inside_clone_new_leaves_ready_without_a_record(self, tmp_path, monkeypatch):
        from vsdd.state import cmd_init

        built = team(tmp_path, enabled=True)

        def raise_once(*args, **kwargs):
            raise RuntimeError("killed in the record write")

        monkeypatch.setattr(cmd_init, "clone_new", raise_once)
        code, data, err = _joined(built)
        assert code == 2, err
        # The mount stands, the record does not (D6: the sync's to remake).
        assert (built.clone / ".factory").exists()
        assert _record_of(built.clone) is None
        code, data, err = _joined(built)
        assert (code, data["state"]) == (0, "ready"), err
        assert _record_of(built.clone) is None  # a ready project gets no join
        assert git(built.clone, "config", "branch.factory-artifacts.remote") == "shared"


class TestOddNames:
    def test_slashed_remote_and_accented_label(self, tmp_path):
        built = team(tmp_path, enabled=True, remote="team/up")
        code, data, err = _joined(built, "--label", "ädä's läptop")
        assert (code, data["state"]) == (0, "ready"), err
        record = _record_of(built.clone)
        assert record is not None
        assert record["label"] == "ädä's läptop"
        assert data["team"]["remote"] == "team/up"
        assert git(built.clone, "config", "branch.factory-artifacts.remote") == "team/up"
