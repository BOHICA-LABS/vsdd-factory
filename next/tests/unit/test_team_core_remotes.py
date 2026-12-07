"""``remotes.branch_remote``, the holders twin and ``detect`` under any
remote (plan 3.3, 3.4; facts T1 and T3, D33-12 part 1)."""

from __future__ import annotations

import dis
import subprocess
import sys
from pathlib import Path

import pytest

from vsdd.state import commits, mount, remotes
from vsdd.state.gitrun import GitError, git
from vsdd.state.mount import STATE_BRANCH
import tests.unit.state_fixtures as fx
from tests.unit._repo import set_keys


def _code_walk(code):
    """The code object and every code object nested in it: the reader's own
    functions, however deeply the scanner nests them."""
    yield code
    for const in code.co_consts:
        if hasattr(const, "co_code"):
            yield from _code_walk(const)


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

    def test_a_tree_fault_counts_as_no_holder(self, tmp_path, monkeypatch):
        """Plan 3.4: file reads only, never raises — an OSError of the tree
        counts as no holder (finding fix-team-core-C1-2). A ref that cannot
        be stat'd raises PermissionError out of ``is_file`` before Python
        3.13; the suite runs on one where it does not, so the fault is
        raised here by hand, and ``detect`` keeps answering through its own
        guard."""
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")

        def forbidden(root_, ref):
            raise PermissionError(13, "Permission denied")

        monkeypatch.setattr(mount, "_ref_exists", forbidden)
        assert mount.remote_holders(root) == []
        assert mount.detect(root) == "none"


class TestGeneratedForms:
    """A generated differential against git itself (findings
    WR-team-core-C1-1 and WR-team-core-C2-1): for every generated text of a
    config file, the file twin's answer equals what git answers for the same
    file — ``state_remotes``, whose listing is git's own — and wherever git
    stops with a bad config line, the twin answers [] (``state_remotes``
    raises ``GitError`` there). The generator is an enumerated product plus
    a sweep of every ASCII code (LF excepted) at eleven slots of the
    template, kept deterministic, so a failure names its text.

    Measured against git 2.50.1 (Apple Git-155) on this machine; the
    continuous-integration floor is git 2.34.1. Every construct in the
    corpus is the core config grammar (headers, quoted subsections, comment
    markers, value quotes and escapes, continuations, CRLF folding, and the
    reader's blank sets and character classifications) that git's config.c
    reader has kept unchanged across those versions, so no case is held out
    of the set for a version difference. The texts where the twin's answer
    deliberately departs from git's listing are the limit cases of
    :class:`TestStatedLimits`, not cases here.
    """

    #: The remote names the corpus can produce, given tracking refs up
    #: front; a form naming a name without a ref holds none, and both
    #: readers answer [] for it — the agreement is the point. A name a ref
    #: cannot carry (a backslash, say) is seeded with none: git's own
    #: listing would refuse to verify it, and the file twin must agree.
    REFABLE = (
        "x", "y", "yy", "sw", "dot", "a.b", "Cap", "caps", "empty", "real",
        "atb", "azb", 'a"b', "aqb", "inline", "noted", "keyed",
        "sub.ext", "a;b", "a#b",
    )

    OPENERS = (
        ("remote", '[remote "x"]'),
        ("dotted", "[remote.Dot]"),
        ("combined", '[remote.a "b"]'),
        ("caps", '[REMOTE "Cap"]'),
        ("core", "[core]"),
        ("branch", '[branch "main"]'),
    )

    BODIES = (
        ("value", ('\turl = ../pool.git',)),
        ("continuation", ('\tx = a\\', '[remote "sw"]')),
        ("quoted_continuation", ('\tx = "a\\', '[remote "sw"]"')),
        ("chained_continuation", ('\tx = a\\', 'b\\', 'c = d')),
        ("comment_backslash", ('\t; note\\', '\turl = v')),
        ("trailing_comment", ('\turl = v ; note',)),
        ("bare_key", ('\tauto', '\turl = v')),
        ("valueless_only", ('\tauto',)),
        ("keyless", ()),
    )

    #: Every ASCII code but LF, tried at eleven slots of the template
    #: ``[remote "x"]\n\turl = v\n`` — the slots of the reader's character
    #: classifications (finding WR-team-core-C1-1: a line trace counts
    #: lines, not the members of a character test, so the corpus tries
    #: every character wherever one may stand).
    SWEEP_SLOTS = (
        ("line_start", '{c}[remote "x"]\n\turl = v\n'),
        ("in_base", '[re{c}mote "x"]\n\turl = v\n'),
        ("after_base", '[remote{c}"x"]\n\turl = v\n'),
        ("after_blank", '[remote {c}"x"]\n\turl = v\n'),
        ("after_quote", '[remote "x"{c}]\n\turl = v\n'),
        ("after_bracket", '[remote "x"]{c}\n\turl = v\n'),
        ("esc_in_extra", '[remote "a\\{c}b"]\n\turl = v\n'),
        ("before_key", '[remote "x"]\n\t{c}url = v\n'),
        ("in_key", '[remote "x"]\n\tur{c}l = v\n'),
        ("after_key", '[remote "x"]\n\turl{c} = v\n'),
        ("esc_in_value", '[remote "x"]\n\turl = a\\{c}b\n'),
    )

    SPECIALS = (
        # The five texts of finding WR-team-core-C1-1, verbatim.
        ("finding_key_then_comment", '[remote "x"]\n\turl = ../pool.git\n\t; a note\n'),
        ("finding_dotted", "[remote.Dot]\n\turl = ../pool.git\n"),
        ("finding_combined", '[remote.a "b"]\n\turl = ../pool.git\n'),
        ("finding_escape_t", '[remote "a\\tb"]\n\turl = ../pool.git\n'),
        ("finding_core_continuation", '[core]\n\tx = a\\\n[remote "y"]\n\turl = ../pool.git\n'),
        # Construct 6: a backslash at the end of a quoted value continues.
        ("finding_quoted_continuation", '[remote "x"]\n\turl = "a\\\n[remote "y\"]"\n'),
        # Construct 7: a second header on the header line.
        ("finding_two_headers", '[remote "x"] [remote "y"]\n\turl = ../pool.git\n'),
        # The same continuation under a branch section (part 5's other half).
        ("branch_continuation", '[branch "main"]\n\tremote = a\\\n[remote "y"]\n\turl = v\n'),
        # A key line with no value marks its section with or without the
        # final newline (finding fix-team-core-C1-1).
        ("valueless_only_no_final_newline", '[remote "x"]\n\tauto'),
        # An empty base is a bad config line; a name whose ref is no refname
        # holds nothing on both sides (finding WR-team-core-C1-1).
        ("empty_header", '[]\n[remote "x"]\n\turl = v\n'),
        ("name_leading_slash", '[remote "/x"]\n\turl = v\n'),
        ("name_trailing_slash", '[remote "x/"]\n\turl = v\n'),
        # The forms of finding WR-team-core-11, dropped from the first
        # differential and put back: all still agree with git.
        ("comment_after_bracket", '[remote "x"] ; a note\n\turl = v\n'),
        ("comment_hashes_header", '[remote "x"] # note\n\turl = v\n'),
        ("key_on_header_line", '[remote "x"] url = v\n'),
        ("dotted_key_on_header_line", "[remote.dot] url = v\n"),
        ("dotted_upper_sub_ext", '[remote.Sub "Ext"]\n\turl = v\n'),
        ("semicolon_inside_quoted_name", '[remote "a;b"]\n\turl = v\n'),
        ("hash_inside_quoted_name", '[remote "a#b"]\n\turl = v\n'),
        ("leading_blanks", '  [remote "x"]\n\turl = v\n'),
        # The unreachable branches of the former line scanner, each of the
        # forms where git stops or bends (finding WR-team-core-C2-1).
        ("blanks_before_quote", '[remote   "x"]\n\turl = v\n'),
        ("tab_before_quote", '[remote\t"cap"]\n\turl = v\n'),
        ("no_quote_after_blank", '[remote x]\n\turl = v\n'),
        ("unclosed_quote_header", '[remote "x\n\turl = v\n'),
        ("blank_after_closing_quote", '[remote "x" ]\n\turl = v\n'),
        ("missing_bracket", '[remote "x"\nurl = v\n'),
        ("bad_header_character", '[remote "x"$]\n\turl = v\n'),
        ("bare_word_header", "[remote\nurl = v\n"),
        ("crlf_lines", '[remote "x"]\r\n\turl = v\r\n[remote "y"]\r\n\turl = w\r\n'),
        ("lone_carriage_return", '[remote "x"]\rurl = v\r\n\turl = w\n'),
        ("bom_head", '﻿[remote "x"]\n\turl = v\n'),
        ("escape_z_header", '[remote "a\\zb"]\n\turl = v\n'),
        ("escape_quote_header", '[remote "a\\"b"]\n\turl = v\n'),
        ("escape_backslash_header", '[remote "a\\\\b"]\n\turl = v\n'),
        ("escape_letter_header", '[remote "a\\qb"]\n\turl = v\n'),
        ("escaped_hash_value", '[remote "x"]\n\turl = a\\#b\n'),
        ("escaped_tab_value", '[remote "x"]\n\turl = a\\tb\n'),
        ("unknown_escape_in_quotes", '[remote "x"]\n\turl = "a\\qb"\n'),
        ("known_escape_in_quotes", '[remote "x"]\n\turl = "a\\tb"\n'),
        ("hash_inside_quoted_value", '[remote "x"]\n\turl = "a#b" ; note\n'),
        ("escape_backslash_eol_value", '[remote "x"]\n\turl = a\\\\\n\tzz = q\n'),
        ("continuation_eof", '[remote "x"]\n\turl = a\\'),
        ("quoted_continuation_eof", '[remote "x"]\n\turl = "a\\'),
        ("valueless_key_outside_remote", '[core]\n\tauto\n[remote "y"]\n\turl = v\n'),
        ("key_newline_sign", '[core]\n\tx\n= v\n'),
        ("keyless_then_valued", '[remote "empty"]\n[branch "main"]\n\tremote = s\n'
                                '[remote "real"]\n\turl = v\n'),
        ("duplicate_names", '[remote "x"]\n\turl = a\n[remote "x"]\n\turl = b\n'),
        ("trailing_dot_base", "[remote.]\n\turl = v\n"),
        ("empty_file", ""),
        ("comment_only", "; nothing here\n# nor here\n"),
        ("junk_line", "@@@\n"),
        ("junk_after_bracket", '[remote "x"]]url = v\n'),
        ("digit_key", '[remote "x"]\n\t1 = v\n'),
        ("junk_after_key", '[remote "x"]\n\turl  v\n'),
        ("quote_then_junk", '[remote "x"y]\n\turl = v\n'),
        ("dot_then_quote", '[remote."x"]\n\turl = v\n'),
        ("space_in_bracket", '[ remote "x"]\n\turl = v\n'),
        ("value_concatenation", '[remote "x"]\n\turl = a"b" ; note\n'),
        ("escape_newline_header", '[remote "a\\\n"]\n\turl = v\n'),
        ("carriage_return_eof", '[remote "x"]\n\turl = v\r'),
    )

    def corpus(self):
        """(label, text) over section kind times construct, plus the named
        specials and the character sweep; the line-ending twin repeats the
        product over CRLF. Enumerated, so a failure names its text."""
        for kind, opener in self.OPENERS:
            for name, lines in self.BODIES:
                yield f"{kind}_{name}", opener + "\n" + "\n".join(lines) + ("\n" if lines else "")
        for kind, opener in self.OPENERS:
            for name, lines in self.BODIES:
                text = opener + "\r\n" + "\r\n".join(lines) + ("\r\n" if lines else "")
                yield f"crlf_{kind}_{name}", text
        for label, text in self.SPECIALS:
            yield label, text
        for slot, template in self.SWEEP_SLOTS:
            for code in range(128):
                if code == 10:  # a newline redraws the lines themselves
                    continue
                yield f"sweep_{slot}_{code:02x}", template.format(c=chr(code))

    def test_differential_matches_git(self, tmp_path, monkeypatch):
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        root = _repo(tmp_path, "generated")
        config = root / ".git" / "config"
        tip = _tip(root)
        for name in self.REFABLE:  # every tracking ref the forms could need
            ref = root / ".git" / "refs" / "remotes" / name / STATE_BRANCH
            ref.parent.mkdir(parents=True, exist_ok=True)
            ref.write_text(tip + "\n", encoding="utf-8")

        def oracle(label, text):
            try:
                return mount.state_remotes(root)
            except GitError:
                return []  # git stops with 'bad config line' for this file

        # The line trace: every line of the character reader and of the
        # name filter must run while the corpus runs; a branch the
        # differential cannot reach is removed, not kept. (The file shell's
        # fault branches — an OSError of the tree — are exercised by their
        # own tests, which fault it by hand.)
        codes = set()
        for name in ("_scan_holders", "_holder_name", "_holder_ref_valid"):
            codes |= set(_code_walk(getattr(mount, name).__code__))
        required = {
            line
            for code in codes
            for _, line in dis.findlinestarts(code)
            if line is not None and line != code.co_firstlineno
        }
        filenames = {code.co_filename for code in codes}
        seen: set[int] = set()

        def tracer(frame, event, arg):
            if event == "call":
                return tracer if frame.f_code.co_filename in filenames else None
            if event == "line":
                seen.add(frame.f_lineno)
            return tracer

        sys.settrace(tracer)
        try:
            for label, text in self.corpus():
                config.write_text(text, encoding="utf-8")
                mine = mount.remote_holders(root)
                assert mine == oracle(label, text), (label, text, mine)
            # Two file faults the string corpus cannot spell: bytes that are
            # not UTF-8, and a configuration gone missing.
            config.write_bytes(b'\xff\xfe[remote "x"]\n\turl = v\n')
            mine = mount.remote_holders(root)
            assert mine == [], mine
            config.unlink()
            assert mount.remote_holders(root) == []
        finally:
            sys.settrace(None)

        missing = required - seen
        assert not missing, self._unread_lines(missing)

    @staticmethod
    def _unread_lines(missing) -> str:
        source = Path(mount.__file__).read_text(encoding="utf-8").splitlines()
        detail = "; ".join(f"{line}: {source[line - 1].strip()}" for line in sorted(missing))
        return f"lines of the reader no generated text reaches: {detail}"


class TestStatedLimits:
    """The cases where the twin deliberately answers otherwise than git's
    own listing (finding WR-team-core-C1-1, part (d)): the twin reads the
    file's grammar and does not run git's value callbacks, and it reads no
    included file. Each case asserts the twin's stated answer; the limit
    itself is stated in rewrite/spec/topics/state-directory.md."""

    def _seed(self, tmp_path, config_text, name="limits"):
        root = _repo(tmp_path, name)
        tip = _tip(root)  # before the configuration is replaced by the text
        (root / ".git" / "config").write_text(config_text, encoding="utf-8")
        for name in ("x", "y"):
            ref = root / ".git" / "refs" / "remotes" / name / STATE_BRANCH
            ref.parent.mkdir(parents=True, exist_ok=True)
            ref.write_text(tip + "\n", encoding="utf-8")
        return root

    def test_valueless_remote_callback_keys(self, tmp_path):
        """A valueless url, pushurl, fetch or push makes git's own read die
        ("missing value"), where the twin's grammar still marks the section
        with it: for these texts the differential's oracle is [], and the
        case lives here instead."""
        for key in ("url", "pushurl", "fetch", "push"):
            root = self._seed(tmp_path, f'[remote "x"]\n\t{key}\n', f"limits-{key}")
            assert mount.remote_holders(root) == ["x"], key
            with pytest.raises(GitError):
                mount.state_remotes(root)

    def test_a_valueless_core_key(self, tmp_path):
        """A valueless core key stops ``git show-ref`` and not ``git
        remote``: git's listing itself is divided, and the twin, which runs
        neither, names the section (whose state branch init then asks of
        git)."""
        root = self._seed(tmp_path, '[remote "x"]\n\turl = v\n[core]\n\teditor\n')
        assert mount.remote_holders(root) == ["x"]

    def test_include_path_is_not_followed(self, tmp_path):
        """An include.path adds a remote for git and not for the twin."""
        root = self._seed(
            tmp_path, '[remote "x"]\n\turl = v\n[include]\n\tpath = inc.cfg\n'
        )
        (root / ".git" / "inc.cfg").write_text('[remote "y"]\n\turl = w\n', encoding="utf-8")
        assert mount.remote_holders(root) == ["x"]  # no included file is read
        assert mount.state_remotes(root) == ["x", "y"]  # git's listing has y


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


class TestHolderRefRule:
    """WR-team-core-C1-1 (d1) and fix-team-core-C2-1, brought to tests by
    the wave-3 unit (finding WR-team-sync-13: the hunks landed with none of
    their tests)."""

    def _names(self):
        """The 14 measured names of the finding: git's check-refname-format
        is the one oracle for the whole ref."""
        return [
            "a b", "a..b", ".x", "x.lock", "a~b", "a^b", "a:b", "a?b",
            "a*b", "a[b", "a\\b", "a@{b", "x/", "/x",
        ]

    def test_the_whole_ref_by_git_check_refname_format(self, tmp_path):
        root = _repo(tmp_path)
        _ = root
        for name in self._names():
            ref = f"refs/remotes/{name}/{STATE_BRANCH}"
            proc = subprocess.run(
                ["git", "check-refname-format", ref],
                capture_output=True, text=True,
            )
            git_says = proc.returncode == 0
            assert mount._holder_ref_valid(name) == git_says, name

    def test_good_names_pass_and_drive_holders(self, tmp_path):
        root = _repo(tmp_path)
        for name in ("up", "team/up", "ok.name"):
            assert mount._holder_ref_valid(name), name
        # end to end: a holder whose ref git refuses names no holder, with
        # the section and the ref written by hand, as the finding wrote them
        config = root / ".git" / "config"
        config.write_text(
            config.read_text(encoding="utf-8")
            + '[remote "a b"]\n\turl = ../pool.git\n',
            encoding="utf-8",
        )
        seeded = root / ".git" / "refs" / "remotes" / "a b" / STATE_BRANCH
        seeded.parent.mkdir(parents=True)
        seeded.write_text(_tip(root) + "\n", encoding="utf-8")
        proc = subprocess.run(
            ["git", "check-refname-format", f"refs/remotes/a b/{STATE_BRANCH}"],
            capture_output=True, text=True,
        )
        assert proc.returncode != 0  # git refuses the ref the file holds
        assert "a b" not in mount.remote_holders(root)
        assert mount.remote_holders(root) == []

    def test_a_git_dir_fault_counts_as_no_holder(self, tmp_path, monkeypatch):
        """fix-team-core-C2-1 — the guard around _git_dirs: a fault reading
        the git directories (EACCES on 3.11/3.12) counts as no holder.
        Break: the guard removed."""
        root = _repo(tmp_path)
        _add_remote(root, "shared")
        _tracking_ref(root, "shared")

        def boom(_root):
            raise PermissionError(13, "the sandbox says no")

        monkeypatch.setattr(mount, "_git_dirs", boom)
        assert mount.remote_holders(root) == []


class TestThePushRefusal:
    """WB-team-core-2 through the push (``commits.push``): for every status
    of ``remotes.branch_remote`` the refusal a person reads is the refusal's
    own message — the command that corrects THAT status, addressed to the
    mount (T-REMOTE). Run as written, it does not refuse again: no push that
    passed is refused and none that was refused passes."""

    def _project(self, tmp_path, *, remote: bool = True):
        root = fx.make_project(tmp_path, remote=remote)
        set_keys(root, "state", push=True)
        return root

    def _run_remedy(self, root, error: str, **subs) -> None:
        _, _, tail = error.partition("run ")
        assert tail.strip(), error
        for placeholder, value in subs.items():
            tail = tail.replace(placeholder, value)
        subprocess.run(
            ["sh", "-c", tail.strip()], cwd=str(root), check=True,
            capture_output=True, env=fx.git_env(),
        )

    def test_upstream_pushes(self, tmp_path):
        root = self._project(tmp_path)
        fx.git(root, "config", f"branch.{STATE_BRANCH}.remote", "origin")
        result = commits.push(root)
        assert result["state"] == "synced" and result["pushed"] is True

    def test_single_remote_without_upstream_pushes(self, tmp_path):
        root = self._project(tmp_path)
        result = commits.push(root)
        assert result["state"] == "synced" and result["pushed"] is True

    def test_none_is_no_refusal(self, tmp_path):
        root = self._project(tmp_path, remote=False)
        result = commits.push(root)
        assert result["state"] == "no_remote" and result["ok"] is True
        assert result["error"] == ""

    def test_ambiguous_names_the_choice_command(self, tmp_path):
        root = self._project(tmp_path)
        second = tmp_path / "second.git"
        subprocess.run(
            ["git", "init", "-q", "--bare", str(second)],
            check=True, capture_output=True, env=fx.git_env(),
        )
        fx.git(root, "remote", "add", "fork", str(second))
        result = commits.push(root)
        assert result["state"] == "refused", result
        assert "has no upstream and 2 remotes" in result["error"]
        assert f"git -C .factory config branch.{STATE_BRANCH}.remote <name>" in result["error"]
        self._run_remedy(root, result["error"], **{"<name>": "origin"})
        again = commits.push(root)
        assert again["state"] == "synced", again

    def test_no_remote_by_a_dot_names_the_choice_command(self, tmp_path):
        root = self._project(tmp_path)
        fx.git(root, "config", f"branch.{STATE_BRANCH}.remote", ".")
        result = commits.push(root)
        assert result["state"] == "refused", result
        assert "no remote of this repository lists" in result["error"]
        assert f"git -C .factory config branch.{STATE_BRANCH}.remote <name>" in result["error"]
        self._run_remedy(root, result["error"], **{"<name>": "origin"})
        again = commits.push(root)
        assert again["state"] == "synced", again

    def test_no_remote_by_an_unlisted_name_names_the_choice_command(self, tmp_path):
        root = self._project(tmp_path)
        fx.git(root, "config", f"branch.{STATE_BRANCH}.remote", "elsewhere")
        result = commits.push(root)
        assert result["state"] == "refused", result
        assert "'elsewhere', which no remote of this repository lists" in result["error"]
        assert f"git -C .factory config branch.{STATE_BRANCH}.remote <name>" in result["error"]
        self._run_remedy(root, result["error"], **{"<name>": "origin"})
        again = commits.push(root)
        assert again["state"] == "synced", again

    def test_other_ref_names_the_merge_command(self, tmp_path):
        root = self._project(tmp_path)
        fx.git(root, "config", f"branch.{STATE_BRANCH}.remote", "origin")
        fx.git(root, "config", f"branch.{STATE_BRANCH}.merge", "refs/heads/main")
        result = commits.push(root)
        assert result["state"] == "refused", result
        assert "refs/heads/main, not its own name" in result["error"]
        command = f"git -C .factory config branch.{STATE_BRANCH}.merge refs/heads/{STATE_BRANCH}"
        assert command in result["error"]
        self._run_remedy(root, result["error"])
        again = commits.push(root)
        assert again["state"] == "synced", again
