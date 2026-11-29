"""The real ``branch_remote`` in the states the stand-in describes
(STACK-delivery-pr-2): every status ``remote_choice`` can answer is one the
team module itself answers for a repository built with real git in the test's
temporary folder — no remote; one remote and no upstream; an upstream set; an
upstream on another ref; several remotes and no upstream. Where the first
stand-in answered otherwise (a free text for one remote, for several), the
real answer holds and pr mode answers P4b with the real message (plan
delivery-pr.md 3.2, P4a and P4b)."""

from __future__ import annotations

import subprocess

from vsdd.state import remotes


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def _project(tmp_path, name: str):
    """A repository with one commit on ``develop`` and no remote."""
    root = tmp_path / name
    root.mkdir()
    _git(root, "init", "-q", "-b", "develop")
    _git(root, "config", "user.email", "factory@example.test")
    _git(root, "config", "user.name", "Factory Test")
    (root / "file.txt").write_text("x\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "initial")
    return root


def _bare(tmp_path, name: str):
    bare = tmp_path / name
    _git(tmp_path, "init", "-q", "--bare", "-b", "develop", str(bare))
    return bare


def test_no_remote_answers_none(tmp_path):
    """The state of P4a: no remote, no upstream — pr mode refuses with
    ``needs a remote``."""
    root = _project(tmp_path, "no-remote")
    choice = remotes.branch_remote(root, "develop")
    assert choice.status == "none"
    assert choice.remote == ""
    assert not choice.ok
    assert "no remote" in choice.message


def test_one_remote_without_upstream_answers_single(tmp_path):
    """One remote and no upstream: the first stand-in refused with a free
    text; the real answer is ``single`` and pr mode delivers to that remote."""
    root = _project(tmp_path, "one")
    _git(root, "remote", "add", "up", str(_bare(tmp_path, "one.git")))
    choice = remotes.branch_remote(root, "develop")
    assert (choice.status, choice.remote) == ("single", "up")
    assert choice.ok


def test_upstream_set_answers_upstream(tmp_path):
    """The stand-in's default: the upstream the fixture's ``push -u`` sets."""
    root = _project(tmp_path, "set")
    _git(root, "remote", "add", "up", str(_bare(tmp_path, "set.git")))
    _git(root, "push", "-q", "-u", "up", "develop")
    choice = remotes.branch_remote(root, "develop")
    assert (choice.status, choice.remote) == ("upstream", "up")
    assert choice.ok


def test_upstream_on_another_ref_answers_other_ref(tmp_path):
    """The state the first stand-in answered ``fork``: the real status is
    ``other_ref`` with the remedy as its message, and pr mode refuses with it
    (P4b)."""
    root = _project(tmp_path, "other")
    _git(root, "remote", "add", "up", str(_bare(tmp_path, "other.git")))
    _git(root, "push", "-q", "-u", "up", "develop")
    _git(root, "config", "branch.develop.merge", "refs/heads/other")
    choice = remotes.branch_remote(root, "develop")
    assert (choice.status, choice.remote) == ("other_ref", "up")
    assert not choice.ok
    assert "refs/heads/other" in choice.message
    assert "run git config branch.develop.merge refs/heads/develop" in choice.message


def test_several_remotes_and_no_upstream_answers_ambiguous(tmp_path):
    """Several remotes and no upstream: the first stand-in answered a free
    text; the real status is ``ambiguous`` and pr mode refuses with its
    remedy, which names the remotes and the command."""
    root = _project(tmp_path, "many")
    _git(root, "remote", "add", "one", str(_bare(tmp_path, "one.git")))
    _git(root, "remote", "add", "two", str(_bare(tmp_path, "two.git")))
    choice = remotes.branch_remote(root, "develop")
    assert choice.status == "ambiguous"
    assert not choice.ok
    assert "one, two" in choice.message
    assert "run git config branch.develop.remote <name>" in choice.message
