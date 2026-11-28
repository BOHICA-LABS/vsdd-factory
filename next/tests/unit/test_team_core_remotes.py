"""``remotes.branch_remote``, the holders twin and ``detect`` under any
remote (plan 3.3, 3.4; facts T1 and T3, D33-12 part 1)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from vsdd.state import mount, remotes
from vsdd.state.gitrun import GitError, git
from vsdd.state.mount import STATE_BRANCH


def _repo(tmp_path: Path, name: str = "proj") -> Path:
    root = tmp_path / name
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "develop", str(root)], check=True,
                   capture_output=True)
    (root / "README.md").write_text("# scratch\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "-c", "user.email=factory@example.test", "-c", "user.name=Factory Test",
        "commit", "-qm", "initial")
    return root


def _tip(root: Path) -> str:
    return git(root, "rev-parse", "develop")


def _add_remote(root: Path, name: str, address: str = "../pool.git") -> None:
    git(root, "remote", "add", name, address)


def _tracking_ref(root: Path, name: str) -> None:
    git(root, "update-ref", f"refs/remotes/{name}/{STATE_BRANCH}", _tip(root))


class TestChoice:
    def test_upstream(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        git(root, "config", "branch.story/S-1.02.remote", "shared")
        git(root, "config", "branch.story/S-1.02.merge", "refs/heads/story/S-1.02")
        choice = remotes.branch_remote(root, "story/S-1.02")
        assert choice.ok is True
        assert choice.status == "upstream" and choice.remote == "shared"
        assert choice.branch == "story/S-1.02"

    def test_upstream_needs_no_merge_key(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        git(root, "config", "branch.f.remote", "shared")
        assert remotes.branch_remote(root, "f").status == "upstream"

    def test_other_ref_and_its_remedy(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        git(root, "config", "branch.story/S-1.02.remote", "shared")
        git(root, "config", "branch.story/S-1.02.merge", "refs/heads/other")
        choice = remotes.branch_remote(root, "story/S-1.02")
        assert choice.ok is False and choice.status == "other_ref"
        assert choice.remote == "shared"
        assert choice.message.endswith(
            "run git config branch.story/S-1.02.merge refs/heads/story/S-1.02"
        )
        git(root, "config", "branch.story/S-1.02.merge", "refs/heads/story/S-1.02")
        assert remotes.branch_remote(root, "story/S-1.02").status == "upstream"

    def test_no_remote_dot_and_its_remedy(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        git(root, "config", "branch.x*.remote", ".")
        choice = remotes.branch_remote(root, "x*")
        assert choice.ok is False and choice.status == "no_remote"
        assert choice.message.endswith("run git config branch.x*.remote <name>")
        # The remedy, with a holder's name for <name>: upstream again.
        git(root, "config", "branch.x*.remote", "shared")
        assert remotes.branch_remote(root, "x*").status == "upstream"

    def test_no_remote_unlisted_name(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        git(root, "config", "branch.b.remote", "elsewhere")
        assert remotes.branch_remote(root, "b").status == "no_remote"

    def test_single(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        choice = remotes.branch_remote(root, "team/up")
        assert choice.ok is True
        assert choice.status == "single" and choice.remote == "shared"

    def test_ambiguous(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _add_remote(root, "pool")
        choice = remotes.branch_remote(root, "team/up")
        assert choice.ok is False and choice.status == "ambiguous"
        assert choice.remote == ""
        assert choice.message.endswith("run git config branch.team/up.remote <name>")

    def test_none_with_remedy(self, tmp_path):
        root = _repo(tmp_path)
        choice = remotes.branch_remote(root, "team/up")
        assert choice.ok is False and choice.status == "none"
        assert choice.remote == ""
        assert choice.message.endswith(
            "run git config branch.team/up.remote <name>, "
            "after git remote add <name> <address>"
        )
        # The remedy: <name> and <address> filled, then the config key.
        _add_remote(root, "shared", "some-address.git")
        git(root, "config", "branch.team/up.remote", "shared")
        assert remotes.branch_remote(root, "team/up").status == "upstream"

    def test_odd_branch_names_are_literal_keys(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        for branch in ("a b", "x*y"):
            git(root, "config", f"branch.{branch}.remote", "shared")
            choice = remotes.branch_remote(root, branch)
            assert choice.status == "upstream", (branch, choice)

    def test_no_git_is_a_git_error(self, tmp_path):
        root = tmp_path / "not-a-repo"
        root.mkdir()
        with pytest.raises(GitError):
            remotes.branch_remote(root, "b")

    def test_a_fault_is_never_none(self, tmp_path, monkeypatch):
        root = _repo(tmp_path)
        _add_remote(root, "shared")

        def broken(*args, **kwargs):
            raise GitError("config exited 128", 128, "config exited 128")

        monkeypatch.setattr(remotes, "git", broken)
        with pytest.raises(GitError):
            remotes.branch_remote(root, "b")

    def test_a_fault_of_the_merge_read_alone_is_never_unset(self, tmp_path, monkeypatch):
        """A git fault read as ``unset`` would answer ``no_remote`` here; it
        raises instead (finding WR-team-core-5: no case faulted only the
        ``branch.<b>.merge`` read)."""
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        git(root, "config", "branch.b.remote", "shared")
        real = remotes.git

        def broken(cwd, *args, **kwargs):
            if "branch.b.merge" in [str(one) for one in args]:
                raise GitError("config exited 128", 128, "config exited 128")
            return real(cwd, *args, **kwargs)

        monkeypatch.setattr(remotes, "git", broken)
        with pytest.raises(GitError):
            remotes.branch_remote(root, "b")


class TestHolders:
    def test_none(self, tmp_path):
        root = _repo(tmp_path)
        assert mount.remote_holders(root) == []
        assert mount.remote_holders(root) == mount.state_remotes(root)

    def test_one_and_two(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        assert mount.remote_holders(root) == []  # no ref yet
        _tracking_ref(root, "shared")
        assert mount.remote_holders(root) == ["shared"]
        _add_remote(root, "pool")
        _tracking_ref(root, "pool")
        assert mount.remote_holders(root) == ["pool", "shared"]
        assert mount.remote_holders(root) == mount.state_remotes(root)

    def test_slashed_and_quoted_names(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "team/up")
        _tracking_ref(root, "team/up")
        _add_remote(root, 'we"ird')
        _tracking_ref(root, 'we"ird')
        assert mount.remote_holders(root) == sorted(["team/up", 'we"ird'])
        assert mount.remote_holders(root) == mount.state_remotes(root)

    def test_caps_header_word(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "Caps")
        _tracking_ref(root, "Caps")
        config = root / ".git" / "config"
        text = config.read_text(encoding="utf-8")
        config.write_text(text.replace("[remote", '[Remote', 1), encoding="utf-8")
        assert mount.remote_holders(root) == ["Caps"]
        assert mount.remote_holders(root) == mount.state_remotes(root)

    def test_packed_and_loose(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        _add_remote(root, "pool")
        _tracking_ref(root, "pool")
        git(root, "pack-refs", "--all")
        assert mount.remote_holders(root) == ["pool", "shared"]
        assert mount.remote_holders(root) == mount.state_remotes(root)

    def test_keyless_section_before_another_section(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        config = root / ".git" / "config"
        text = config.read_text(encoding="utf-8")
        # A keyless remote section followed by a [branch] section: git does
        # not list the keyless remote, so the holders twin must not either.
        config.write_text(
            '[remote "empty"]\n[branch "main"]\n\tremote = shared\n\tmerge = '
            "refs/heads/main\n" + text,
            encoding="utf-8",
        )
        git(root, "update-ref", f"refs/remotes/empty/{STATE_BRANCH}", _tip(root))
        assert mount.remote_holders(root) == ["shared"]
        assert mount.remote_holders(root) == mount.state_remotes(root)

    def test_a_slashed_branch_is_no_remote(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        # A branch x/F on shared is refs/remotes/shared/x/F, as a remote
        # shared/x would have it (T1): it names no remote.
        git(root, "update-ref", f"refs/remotes/shared/x/{STATE_BRANCH}", _tip(root))
        assert mount.remote_holders(root) == ["shared"]

    def test_absent_unreadable_and_binary_config(self, tmp_path):
        root = _repo(tmp_path)
        config = root / ".git" / "config"
        text = config.read_bytes()
        config.unlink()
        assert mount.remote_holders(root) == []  # absent
        config.write_bytes(text + b'\xff\xfe[remote "x"]\n')  # not UTF-8
        assert mount.remote_holders(root) == []  # still only file reads, never raises

    def test_ties_to_state_remotes_with_a_pushed_branch(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        git(root, "update-ref", f"refs/remotes/shared/keep/{STATE_BRANCH}", _tip(root))
        assert mount.remote_holders(root) == mount.state_remotes(root)


class TestHolderForms:
    """The configurations git's own reader accepts, each answered alike by
    the file twin and by git itself (differential: finding
    WR-team-core-C1-1; S1 is meant to be closed)."""

    #: A name a ref can carry: no blank, tab or backslash, which git refuses
    #: in refnames. Forms naming an unrefable remote hold no tracking ref,
    #: and both readers answer [] there — the agreement is the point.
    REFABLE = ("semi", "noted", "inline", "dot", "tabbed", "real", "empty",
               "x", "y", "a.b", "sub.ext", "sub.Ext", "team/up", 'we"ird',
               "Caps", "caps", "a;b", "a#b")

    def _project_with(self, tmp_path, suffix: str, text: str):
        root = _repo(tmp_path, f"form-{suffix}")
        config = root / ".git" / "config"
        config.write_text(config.read_text(encoding="utf-8") + text, encoding="utf-8")
        for name in self.REFABLE:  # every tracking ref the forms could need
            git(root, "update-ref", f"refs/remotes/{name}/{STATE_BRANCH}", _tip(root))
        return root

    def forms(self):
        """(label, tail, expected) over the constructs git reads. The five
        first are the cases of finding WR-team-core-C1-1: a comment never
        unkeys a section; the dotted form is lowercased; the combined form
        joins the dotted and the quoted part with a dot; a quoted name is
        verbatim, a tab and all; a value's trailing backslash swallows the
        next line even when it opens a section. The rest covers the forms of
        finding WR-team-core-11 and the probe: escapes, comments inside
        quotes, comment-continuation asymmetry, chained continuations, a
        keyless section, and a key line after a value comment."""
        yield "key_then_comment", '[remote "x"]\n\turl = ../p.git\n; a note\n', ["x"]
        yield "dotted_lowercases", "[remote.Dot]\n\turl = ../p.git\n", ["dot"]
        yield "dotted_plus_quoted", '[remote.a "b"]\n\turl = ../p.git\n', ["a.b"]
        yield "quoted_verbatim_tab", '[remote "a\tb"]\n\turl = ../p.git\n', []
        yield "swallowed_header", '[remote "x"]\n\turl = a\\\n[remote "y"]\n\turl = b\n', ["x"]
        yield "comment_trails_header", '[remote "noted"] # note\n\turl = ../p.git\n', ["noted"]
        yield "key_on_header_line", '[remote "inline"] url = ../p.git\n', ["inline"]
        yield "dotted_old_form", "[remote.dot] url = ../p.git\n", ["dot"]
        yield "tab_before_quote", '[remote\t"tabbed"] url = ../p.git\n', ["tabbed"]
        yield "mixed_case_word", '[Remote "Caps"]\n\turl = ../p.git\n', ["Caps"]
        yield "combined_case_parts", '[remote.Sub "Ext"]\n\turl = ../p.git\n', ["sub.Ext"]
        yield "escape_quote", '[remote "we\\"ird"]\n\turl = ../p.git\n', ['we"ird']
        yield "semicolon_inside_quotes", '[remote "a;b"]\n\turl = ../p.git\n', ["a;b"]
        yield "hash_inside_quotes", '[remote "a#b"]\n\turl = ../p.git\n', ["a#b"]
        yield "leading_blanks", '  [remote "caps"]\n\turl = ../p.git\n', ["caps"]
        yield "comment_ending_in_backslash", '[remote "x"]\n; note\\\n[remote "y"]\n\turl = c\n', ["y"]
        yield "chained_continuation", '[remote "x"]\n\turl = a\\\nb\\\n[remote "y"]\n\turl = c\n', ["x"]
        yield "keyless_then_other", (
            '[remote "empty"]\n[branch "main"]\n\tremote = shared\n'
            '[remote "real"]\n\turl = ../p.git\n'
        ), ["real"]
        yield "value_comment_then_section", (
            '[remote "x"]\n\turl = a ; note\n[remote "y"]\n\turl = c\n'
        ), ["x", "y"]

    def test_each_form_matches_git(self, tmp_path):
        for label, text, expected in self.forms():
            root = self._project_with(tmp_path, label, text)
            mine = mount.remote_holders(root)
            theirs = mount.state_remotes(root)
            assert mine == theirs, (label, mine, theirs)
            assert mine == sorted(expected), (label, mine)


class TestDetect:
    def test_unmounted_for_any_holder_with_no_git_on_path(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        env_path = root / "emptybin"
        env_path.mkdir()
        import os

        saved = os.environ["PATH"]
        try:
            os.environ["PATH"] = str(env_path)
            assert mount.detect(root) == "unmounted"
        finally:
            os.environ["PATH"] = saved

    def test_none_without_a_holder(self, tmp_path):
        root = _repo(tmp_path)
        assert mount.detect(root) == "none"

    def test_unmounted_through_the_facade_operand(self, tmp_path):
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")
        from vsdd.state import detect as facade

        assert facade(root) == "unmounted"
