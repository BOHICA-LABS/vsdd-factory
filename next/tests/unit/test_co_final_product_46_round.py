"""This round's guard: the added lines the flag story checks judge are each
hunk's own ``+`` lines (finding fix-red-by-removal-C2-4).

Three plays stand on a scratch repository, the reviewer's top among them:
a file name that holds ``[``, a ``GIT_DIFF_OPTS`` in the environment, and
a textconv driver on the source files. On the base the first reads a
neighbour's hunk into the bracketed name, the second counts context lines
as added, and the third sees no added line at all; each of the three is a
row of ``co_final_product_46_breaks.json``. The bound sits beside them:
with none of the three conditions the answers are the base's, and a
setting the caller inherited leaves the call's environment as it came.

The confirmation round adds three plays: a blank context line printed
without its space under ``diff.suppressBlankEmpty=true`` still advances
the count (co-final-product-46-C1-1), and two renames are held — one
under a textconv driver, one between names that hold ``[ab]`` beside a
changed neighbour (co-final-product-46-C1-2).

The close-out's round on the per-file call adds the submodule plays and
the one-home plays: a moved gitlink's one ``+Subproject commit`` line is
seen under a person's ``diff.submodule=log`` and ``=diff`` alike, a patch
of two files' diffs lends the first hunk no header line
(finding ORCH-881), the call leaves the process environment as it came
and the four literal pathspec settings have the one home
``vsdd.state.gitrun.LITERAL_PATHSPECS`` that flush and scanner read
alike (finding ORCH-882), and two settings that no earlier test failed
without — an inherited ``GIT_ICASE_PATHSPECS=1`` over case twins and an
inherited ``GIT_NOGLOB_PATHSPECS=1`` — leave the plain answer.
"""

from __future__ import annotations

import os
import subprocess

import pytest

from vsdd.flags import scanner as SC


def _git(root, *args: str) -> None:
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, env=env)


def _rev(root, name: str) -> str:
    out = subprocess.run(
        ["git", "rev-parse", name], cwd=root, check=True, capture_output=True, text=True
    )
    return out.stdout.strip()


def _reviewer_world(root) -> tuple[str, str]:
    """The reviewer's top: the head adds lines 3 to 6 to ``[ab].py`` and
    changes line 2 of ``a.py``. The attributes name a textconv driver for
    the source files, which only the third play turns on."""
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "factory@example.test")
    _git(root, "config", "user.name", "Factory Test")
    (root / "a.py").write_text("l1\nl2\nl3\n")
    (root / "[ab].py").write_text("m1\nm2\n")
    (root / ".gitattributes").write_text("*.py diff=hide\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _rev(root, "HEAD")
    (root / "a.py").write_text("l1\nL2\nl3\n")
    (root / "[ab].py").write_text("m1\nm2\nm3\nm4\nm5\nm6\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "head")
    return base, _rev(root, "HEAD")


#: The one plain answer of the reviewer's world, whatever the conditions.
_PLAIN_ANSWER = {
    "[ab].py": frozenset({3, 4, 5, 6}),
    "a.py": frozenset({2}),
}


def test_added_lines_bracket_name_reads_its_own_file(tmp_path):
    base, head = _reviewer_world(tmp_path)
    answer = SC.added_lines(tmp_path, base, head)
    assert answer == _PLAIN_ANSWER
    chosen = SC.added_lines(tmp_path, base, head, files=["[ab].py"])
    assert chosen == {"[ab].py": frozenset({3, 4, 5, 6})}


def test_added_lines_with_diff_opts_counts_only_plus_lines(tmp_path, monkeypatch):
    base, head = _reviewer_world(tmp_path)
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u3")
    assert SC.added_lines(tmp_path, base, head) == _PLAIN_ANSWER


def test_added_lines_sees_through_a_textconv(tmp_path):
    base, head = _reviewer_world(tmp_path)
    _git(tmp_path, "config", "diff.hide.textconv", "true")
    assert SC.added_lines(tmp_path, base, head) == _PLAIN_ANSWER


def test_added_lines_bound_plain_world_answers_as_before(tmp_path):
    """None of the three conditions: plain names, no setting, no driver.
    Two one-line additions apart in one file, a deletion only, a rename
    that also adds a line keyed by its new name, and a selection."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "factory@example.test")
    _git(tmp_path, "config", "user.name", "Factory Test")
    (tmp_path / "plain.py").write_text("l1\nl2\nl3\nl4\nl5\nl6\nl7\nl8\n")
    (tmp_path / "gone.txt").write_text("bye\n")
    (tmp_path / "moved.txt").write_text("keep\nthis\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _rev(tmp_path, "HEAD")
    (tmp_path / "plain.py").write_text("l1\nADD1\nl3\nl4\nl5\nADD5\nl7\nl8\n")
    (tmp_path / "gone.txt").write_text("")
    (tmp_path / "moved.txt").write_text("keep\nthis\nplus\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "head")
    head = _rev(tmp_path, "HEAD")

    answer = SC.added_lines(tmp_path, base, head)
    assert answer["plain.py"] == frozenset({2, 6})
    assert answer["gone.txt"] == frozenset()
    assert answer["moved.txt"] == frozenset({3})
    chosen = SC.added_lines(tmp_path, base, head, files=["plain.py"])
    assert chosen == {"plain.py": frozenset({2, 6})}


def test_an_inherited_pathspec_setting_survives_the_call(tmp_path, monkeypatch):
    """A person's own global pathspec settings ride the environment into
    the call; the answer stays the plain one and the inherited values are
    what the environment carries after it."""
    base, head = _reviewer_world(tmp_path)
    monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
    monkeypatch.setenv("GIT_GLOB_PATHSPECS", "1")
    assert SC.added_lines(tmp_path, base, head) == _PLAIN_ANSWER
    assert os.environ["GIT_LITERAL_PATHSPECS"] == "1"
    assert os.environ["GIT_GLOB_PATHSPECS"] == "1"


def test_hunk_body_plus_lines_and_the_header_only_range():
    from vsdd.state.gitrun import GitError

    # two '+' blocks parted by context lines: the context advances the
    # count, is never added, and the '@@' range that spans it is not read
    assert SC._added_of_patch(b"@@ -1,3 +1,5 @@\n a\n+p\n b\n+q\n c\n") == frozenset(
        {2, 4}
    )
    # two hunks, a deletion apiece, one line added apiece
    assert SC._added_of_patch(b"@@ -2 +2 @@\n-a\n+A\n@@ -5 +5 @@\n-b\n+B\n") == frozenset(
        {2, 5}
    )
    # a header with no line after it counts the range it declares
    assert SC._added_of_patch(b"@@ -2,3 +4,5 @@ x\n") == frozenset({4, 5, 6, 7, 8})
    assert SC._added_of_patch(b"@@ -5 +6 @@ x\n") == frozenset({6})
    # a line that starts the patch but is no @@ hunk of D11's grammar
    with pytest.raises(GitError):
        SC._added_of_patch(b"@@ bad @@\n")


def test_a_blank_context_line_without_its_space_counts():
    """Inside a hunk an empty line is a blank context line, which git
    prints with no leading space under ``diff.suppressBlankEmpty=true``;
    it advances the count like any context line
    (co-final-product-46-C1-1)."""
    assert SC._added_of_patch(b"@@ -1,4 +1,5 @@\n a\n\n b\n+NEW\n c\n") == frozenset({4})


def test_a_suppressed_blank_context_line_keeps_the_plain_answer(tmp_path, monkeypatch):
    """The world of co-final-product-46-C1-1: the head inserts ``NEW`` as
    line 4 of ``x.txt`` = ``a\\n\\nb\\nc\\n``. Under a ``GIT_DIFF_OPTS`` in
    the environment with the repository set to suppress blank-empty context
    lines, the answer is still the plain one."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "factory@example.test")
    _git(tmp_path, "config", "user.name", "Factory Test")
    (tmp_path / "x.txt").write_text("a\n\nb\nc\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _rev(tmp_path, "HEAD")
    (tmp_path / "x.txt").write_text("a\n\nb\nNEW\nc\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "head")
    head = _rev(tmp_path, "HEAD")

    assert SC.added_lines(tmp_path, base, head) == {"x.txt": frozenset({4})}
    _git(tmp_path, "config", "diff.suppressBlankEmpty", "true")
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u3")
    assert SC.added_lines(tmp_path, base, head) == {"x.txt": frozenset({4})}


def test_a_rename_under_a_textconv_is_read_without_it(tmp_path):
    """The rename branch carries ``--no-textconv`` too: ``old.py`` renamed
    to ``new.py`` with one line appended, under a textconv driver on
    ``*.py``, answers the line the rename carries
    (co-final-product-46-C1-2)."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "factory@example.test")
    _git(tmp_path, "config", "user.name", "Factory Test")
    (tmp_path / "old.py").write_text("".join(f"l{i}\n" for i in range(1, 21)))
    (tmp_path / ".gitattributes").write_text("*.py diff=hide\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _rev(tmp_path, "HEAD")
    os.rename(tmp_path / "old.py", tmp_path / "new.py")
    (tmp_path / "new.py").write_text("".join(f"l{i}\n" for i in range(1, 21)) + "n21\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "head")
    head = _rev(tmp_path, "HEAD")
    _git(tmp_path, "config", "diff.hide.textconv", "true")

    assert SC.added_lines(tmp_path, base, head) == {"new.py": frozenset({21})}


def test_a_rename_whose_names_hold_brackets_is_read_literally(tmp_path):
    """A rename's two paths are both read literally: renaming ``o[ab].py``
    to ``n[ab].py`` (line 21 appended) beside a changed ``oa.py`` answers
    each file its own line, none of the neighbour's
    (co-final-product-46-C1-2)."""
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "factory@example.test")
    _git(tmp_path, "config", "user.name", "Factory Test")
    (tmp_path / "o[ab].py").write_text("".join(f"g{i}\n" for i in range(1, 21)))
    (tmp_path / "oa.py").write_text("k1\nk2\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    base = _rev(tmp_path, "HEAD")
    os.rename(tmp_path / "o[ab].py", tmp_path / "n[ab].py")
    (tmp_path / "n[ab].py").write_text("".join(f"g{i}\n" for i in range(1, 21)) + "n21\n")
    (tmp_path / "oa.py").write_text("k1\nK2\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "head")
    head = _rev(tmp_path, "HEAD")

    assert SC.added_lines(tmp_path, base, head) == {
        "n[ab].py": frozenset({21}),
        "oa.py": frozenset({2}),
    }


def _submodule_world(root, setting: str) -> tuple[str, str, str]:
    """A repository with a submodule added at ``added`` and bumped at
    ``head``, and ``diff.submodule`` = ``setting`` in the repository's own
    configuration — the two submodule worlds of the report's instrument."""
    inner = root / "inner"
    inner.mkdir()
    _git(inner, "init", "-q", "-b", "main")
    _git(inner, "config", "user.email", "factory@example.test")
    _git(inner, "config", "user.name", "Factory Test")
    (inner / "in.py").write_text("i1\ni2\ni3\n")
    _git(inner, "add", "-A")
    _git(inner, "commit", "-q", "-m", "one")

    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "factory@example.test")
    _git(root, "config", "user.name", "Factory Test")
    (root / "top.py").write_text("t1\nt2\nt3\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _rev(root, "HEAD")
    _git(root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(inner), "mod")
    _git(root, "commit", "-q", "-m", "with module")
    added = _rev(root, "HEAD")
    (inner / "in.py").write_text("i1\ni2\ni3\ni4\n")
    (inner / "in2.py").write_text("n1\n")
    _git(inner, "add", "-A")
    _git(inner, "commit", "-q", "-m", "two")
    _git(
        root,
        "-c", "protocol.file.allow=always",
        "-C", str(root / "mod"), "pull", "-q", "origin", "main",
    )
    (root / "top.py").write_text("t1\nt2\nt3\nt4\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "bump")
    head = _rev(root, "HEAD")
    _git(root, "config", "diff.submodule", setting)
    return base, added, head


@pytest.mark.parametrize("setting", ["log", "diff"])
def test_a_moved_gitlinks_single_line_under_both_submodule_settings(tmp_path, setting):
    """Under the person's ``diff.submodule=log`` and ``=diff`` alike, the
    gitlink's own patch is its one ``+Subproject commit`` line: the
    per-file call pins the submodule form to ``short``, the answer no
    longer follows the setting (finding ORCH-881)."""
    root = tmp_path / "w"
    root.mkdir()
    base, added, head = _submodule_world(root, setting)
    first = SC.added_lines(root, base, added)
    assert first["mod"] == frozenset({1})
    second = SC.added_lines(root, added, head)
    assert second["mod"] == frozenset({1})
    assert second["top.py"] == frozenset({4})


def test_a_second_files_patch_header_is_no_added_line():
    """A patch of two files' diffs in one body: the second file's
    ``diff --git`` and ``+++`` header lines are no added line of the first
    file's hunk — the hunk ends where its declared lines are read (finding
    ORCH-881)."""
    patch = (
        b"diff --git a/a.txt b/a.txt\n"
        b"index 1111111..2222222 100644\n"
        b"--- a/a.txt\n"
        b"+++ b/a.txt\n"
        b"@@ -2 +2 @@\n"
        b"-old\n"
        b"+new\n"
        b"diff --git a/b.txt b/b.txt\n"
        b"index 3333333..4444444 100644\n"
        b"--- a/b.txt\n"
        b"+++ b/b.txt\n"
        b"@@ -1 +1 @@\n"
        b"-x\n"
        b"+y\n"
    )
    assert SC._added_of_patch(patch) == frozenset({1, 2})


def test_a_context_line_of_a_two_diff_patch_owes_its_decrement():
    """The first hunk of a two-file patch carries context lines — the ``' '``
    line and the suppressed blank context line — and each is one of the
    hunk's declared lines on both sides: the hunk is spent at the second
    file's ``diff --git``, whose ``+++ b/`` header is no added line (check
    co-final-product-151-C1-2)."""
    patch = (
        b"diff --git a/a.txt b/a.txt\n"
        b"index 1111111..2222222 100644\n"
        b"--- a/a.txt\n"
        b"+++ b/a.txt\n"
        b"@@ -1,4 +1,4 @@\n"
        b" a\n"
        b"\n"
        b"-b\n"
        b"+B\n"
        b" c\n"
        b"diff --git a/b.txt b/b.txt\n"
        b"index 3333333..4444444 100644\n"
        b"--- a/b.txt\n"
        b"+++ b/b.txt\n"
        b"@@ -1 +1 @@\n"
        b"-x\n"
        b"+y\n"
    )
    assert SC._added_of_patch(patch) == frozenset({3, 1})


def test_the_scanners_call_leaves_the_process_environment_alone(tmp_path, monkeypatch):
    """While the per-file call runs, the four settings are no property of
    the process environment: a stand-in of ``_run`` reads ``os.environ``
    inside the call, and it is what the caller left (finding ORCH-882)."""
    import vsdd.state.gitrun as gitrun

    base, head = _reviewer_world(tmp_path)
    before = dict(os.environ)
    seen: list[dict] = []
    real = gitrun._run

    def recording(cwd, args, **kwargs):
        seen.append(dict(os.environ))
        return real(cwd, args, **kwargs)

    monkeypatch.setattr(gitrun, "_run", recording)
    assert SC.added_lines(tmp_path, base, head) == _PLAIN_ANSWER
    assert seen and all(snapshot == before for snapshot in seen)
    assert dict(os.environ) == before


def test_the_four_settings_have_one_home(tmp_path, monkeypatch):
    """The four settings' one home is ``vsdd.state.gitrun.LITERAL_PATHSPECS``:
    the flush reads it, and the scanner's per-file call is handed that very
    object as its environment (finding ORCH-882)."""
    import vsdd.state.commits as commits
    import vsdd.state.gitrun as gitrun

    assert commits._LITERAL_PATHSPECS is gitrun.LITERAL_PATHSPECS
    base, head = _reviewer_world(tmp_path)
    real = gitrun.git_bytes
    handed: list[dict] = []

    def spy(cwd, *args, **kwargs):
        handed.append(kwargs.get("env") or {})
        return real(cwd, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git_bytes", spy)
    SC.added_lines(tmp_path, base, head)
    assert handed
    assert all(item is gitrun.LITERAL_PATHSPECS for item in handed if item)


#: The case twins' contents at each commit: line 2 of each name changes,
#: so the answer holds one added line apiece.
_A_PY_AT_BASE = "u1\nu2\nu3\n"
_A_PY_AT_HEAD = "u1\nU2\nu3\n"
_UPPER_AT_BASE = "U1\nU2\nU3\n"
_UPPER_AT_HEAD = "U1\nu2\nU3\n"


def _git_piped(root, *args: str, stdin: bytes = b"") -> str:
    """Run git with bytes on standard input and answer its own: the
    case-twin world feeds ``hash-object`` and ``update-index`` their
    bytes, and reads ``ls-tree`` back."""
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    done = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        input=stdin,
        env=env,
    )
    return done.stdout.decode()


def _stage_case_twins(root, plain: str, upper: bytes) -> None:
    """One step of the case-twin world: ``a.py`` is written onto the disk
    and added by its own name, and ``A.py`` enters git through the index
    in bytes — ``git hash-object -w --stdin`` for the content, then ``git
    update-index --add --index-info`` for the entry, the one line on
    standard input, so that no process argument carries the name
    (ORCH-1137)."""
    (root / "a.py").write_text(plain)
    _git(root, "add", "a.py")
    blob = _git_piped(root, "hash-object", "-w", "--stdin", stdin=upper).strip()
    entry = f"100644 {blob}\tA.py\n"
    _git_piped(root, "update-index", "--add", "--index-info", stdin=entry.encode())


def _icase_world(root) -> tuple[str, str]:
    """The world of two names that differ by letter case alone, made to
    stand on every disk: the second twin never stands on the disk, which
    a disk that folds case would hold as one file for both. Answers the
    base and head commits; each holds both entries."""
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "factory@example.test")
    _git(root, "config", "user.name", "Factory Test")
    _stage_case_twins(root, _A_PY_AT_BASE, _UPPER_AT_BASE.encode())
    _git(root, "commit", "-q", "-m", "base")
    base = _rev(root, "HEAD")
    _stage_case_twins(root, _A_PY_AT_HEAD, _UPPER_AT_HEAD.encode())
    _git(root, "commit", "-q", "-m", "head")
    return base, _rev(root, "HEAD")


def test_an_inherited_icase_pathspec_setting_leaves_the_plain_answer(
    tmp_path, monkeypatch
):
    """Two files whose names differ by case alone, under an inherited
    ``GIT_ICASE_PATHSPECS=1``: the plain answer, the per-file call forcing
    the fourth setting off beside literal (the report's cell ``icase1``;
    finding ORCH-882, tests only). ``A.py`` enters git through the index
    in bytes and never stands on the disk: a disk that folds case holds
    one file for both names (ORCH-1137)."""
    base, head = _icase_world(tmp_path)
    monkeypatch.setenv("GIT_ICASE_PATHSPECS", "1")
    assert SC.added_lines(tmp_path, base, head) == {
        "a.py": frozenset({2}),
        "A.py": frozenset({2}),
    }


def test_the_icase_worlds_second_name_never_stands_on_the_disk(tmp_path):
    """The repair holds on this machine (ORCH-1137): after the world is
    built, the folder holds no two names equal under ``str.casefold`` and
    no entry named ``A.py``, and each commit holds both entries."""
    base, head = _icase_world(tmp_path)
    names = [
        str(p.relative_to(tmp_path))
        for p in sorted(tmp_path.rglob("*"))
        if ".git" not in p.parts
    ]
    assert names, "the world wrote nothing"
    assert "a.py" in names
    assert "A.py" not in names
    assert len(names) == len({name.casefold() for name in names})
    for commit in (base, head):
        listed = _git_piped(tmp_path, "ls-tree", "-r", "--name-only", commit)
        assert set(listed.splitlines()) == {"A.py", "a.py"}


def test_an_inherited_noglob_pathspec_setting_leaves_the_plain_answer(
    tmp_path, monkeypatch
):
    """The reviewer's world under a person's inherited
    ``GIT_NOGLOB_PATHSPECS=1``: the plain answer, the per-file call forcing
    it off beside literal (the report's cell ``noglob1``; finding ORCH-882,
    tests only). Beside it the person carries ``GIT_ICASE_PATHSPECS=1``:
    git 2.43.0 tolerates literal beside a lone inherited noglob (measured,
    the call answers plainly with the noglob line out of the four), so the
    play carries the second setting a person's shell may hold — the pair
    the four keep off."""
    base, head = _reviewer_world(tmp_path)
    monkeypatch.setenv("GIT_NOGLOB_PATHSPECS", "1")
    monkeypatch.setenv("GIT_ICASE_PATHSPECS", "1")
    assert SC.added_lines(tmp_path, base, head) == _PLAIN_ANSWER
