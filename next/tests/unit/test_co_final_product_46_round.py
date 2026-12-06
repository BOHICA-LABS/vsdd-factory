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
