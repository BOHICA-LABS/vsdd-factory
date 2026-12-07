"""The marked-lines reader of the flag story check, under the settings of
the person's git (finding ORCH-880): a marker in a file whose name git
quotes excuses nothing in another file, a blank context line printed
without its space moves no mark, an honest marker keeps its excuse under
``diff.noprefix``, under a textconv and in a quoted-name file, and the
line before an added line carries the mark whether the diff prints it or
not. Each test is red on the tree before the round's fix (measured on
49734b15e on 2026-12-06); ``test_the_line_before_an_added_line_carries_
the_mark`` pins the plain mid-file case that the base already answered
right, beside the red one.

The gitlink tests (finding co-final-product-73-C1-1, red on the round's
mark 83c9f4aaa): a submodule added or moved by a story is an entry of mode
``160000`` whose one added line, ``Subproject commit <sha>``, carries no
mark — the reader skips it and the gates answer what the base answered,
instead of a ``git cat-file blob`` fault.

The change-of-kind tests (findings ORCH-937, ORCH-938, red on the sealed
tree 1df988a41051e0f164865bd71358e9b70d16d1df on 2026-12-06): a link
``src/t.py`` replaced by a regular file inside the range has its mark
seen again and its unmarked bypass reported — the added lines come from
the scanner, which reads the change of kind —, the control (the same file
added new) keeps today's answers, a regular file that becomes a link
marks nothing and reports what the base reports, and the non-blob skip
reads the scanner's one home of the ``ls-tree`` parse
(co-final-product-73-C2-1). The second pass (2026-12-06) calls the ruled
conditions of the change-of-kind arm on the scanner directly: a ``100644``
and a ``100755`` head read from their blob and never from the entry's
patch, no line past the blob's last line, no added lines for a head that
is a gitlink, every mode answered by ``entries_at``. A last test
(ORCH-1012, tests only) stands the ``F-USED`` clause down where a link
becomes a file whose one read of the story's flag goes through the
interface with its default named, answering as the same file added new
answers, and a range that adds no read answers the F-USED line."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tests.unit import flags_story_project as world
from vsdd.flags import story_checks as SCK

MARKER = SCK.MARKER

INTERFACE_LINE = "reaches around the interface"


def _git(tree, *args):
    import subprocess

    done = subprocess.run(["git", *args], cwd=tree, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _static(root, tree, base, head):
    from vsdd.config import load
    from vsdd.flags import story_checks as SCK2

    spec = {"story": world.STORY, "head": head, "base": base, "cycle": "c-1", "worktree": tree,
            "config": load(root / ".factory" / "factory.toml")}
    gate = SCK2.Gate(root, spec, since="", suite=None, command=None, base_cases=None,
                     base_tree=None)
    return sorted(gate.static())


def _marked(root, tree, base, head):
    from vsdd.config import load

    return SCK.marked_lines(tree, base, head, load(root / ".factory" / "factory.toml"))


def _heads(root):
    tree = world.worktree_of(root)
    head = _git(tree, "rev-parse", "HEAD")
    return tree, head


@pytest.fixture()
def proj(tmp_path):
    root, _run = world.make_project(tmp_path)
    return root


def _configure(monkeypatch, **settings):
    """Person's git settings of one call, through the environment (the
    configuration of the call alone; nothing is written under the
    person's git configuration)."""
    for name in ("GIT_CONFIG_COUNT", "GIT_DIFF_OPTS"):
        monkeypatch.delenv(name, raising=False)
    pairs = list(settings.items())
    monkeypatch.setenv("GIT_CONFIG_COUNT", str(len(pairs)))
    for index, (key, value) in enumerate(pairs):
        monkeypatch.setenv(f"GIT_CONFIG_KEY_{index}", key)
        monkeypatch.setenv(f"GIT_CONFIG_VALUE_{index}", value)


def test_quoted_name_marks_the_file_that_carries_the_marker(proj, monkeypatch):
    """Play (1): with the default core.quotePath a marker on line 3 of
    ``src/café.py`` is no mark of ``src/aaa.py``, and the unmarked bypass
    on ``src/aaa.py:3`` is reported."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {
        "src/aaa.py": "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n",
        "src/café.py": f"one = 1\ntwo = 2\nthree = 3  # {MARKER} a reason written in another file\n",
    }, "an unmarked bypass, and a marker in a file whose name git quotes")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    lines = _static(proj, tree, base, head)
    assert "F-INTERFACE: src/aaa.py:3 " + INTERFACE_LINE in lines, lines
    assert _marked(proj, tree, base, head) == ["src/café.py:3"]


def test_a_suppressed_blank_context_line_moves_no_mark(proj, monkeypatch):
    """Play (2): under ``diff.suppressBlankEmpty=true`` the mark of
    ``src/note.py:4`` stays on line 4 and the unmarked bypass on line 3
    is reported."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {"src/note.py": "from flagwire import OVERRIDES\n\ntail = 1\n"},
                       "a file with a blank line")
    world.commit_story(proj, {"src/note.py": "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n"
                              f"other = 2  # {MARKER} a reason for the line above it\ntail = 1\n"},
                       "a bypass with no marker, and a marker beside it")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    _configure(monkeypatch, **{"diff.suppressBlankEmpty": "true"})
    lines = _static(proj, tree, base, head)
    assert "F-INTERFACE: src/note.py:3 " + INTERFACE_LINE in lines, lines
    assert _marked(proj, tree, base, head) == ["src/note.py:4"]


def test_an_honest_marker_keeps_its_excuse_when_the_name_git_quotes(proj, monkeypatch):
    """A bypass line that carries the marker keeps its excuse in a file
    whose name git quotes in a patch header."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {
        "src/expliqué.py": f"from flagwire import OVERRIDES\n\nexplained = OVERRIDES[checkout_v2]"
                           f"  # {MARKER} measured elsewhere\n",
    }, "an explained bypass in a file whose name git quotes")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    lines = _static(proj, tree, base, head)
    assert not [one for one in lines
                if one.startswith("F-INTERFACE: src/expliqué.py:3") and INTERFACE_LINE in one], lines
    assert _marked(proj, tree, base, head) == ["src/expliqué.py:3"]


def test_an_honest_marker_keeps_its_excuse_under_a_textconv(proj, monkeypatch):
    """A bypass line that carries the marker keeps its excuse when a
    textconv driver is set on the source files."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {
        ".gitattributes": "*.py diff=hide\n",
        "src/honest.py": f"from flagwire import OVERRIDES\n\nexplained = OVERRIDES[checkout_v2]"
                         f"  # {MARKER} measured elsewhere\n",
    }, "an explained bypass under a textconv attribute")
    _git(tree, "config", "diff.hide.textconv", "true")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    lines = _static(proj, tree, base, head)
    assert not [one for one in lines
                if one.startswith("F-INTERFACE: src/honest.py:3") and INTERFACE_LINE in one], lines
    assert _marked(proj, tree, base, head) == ["src/honest.py:3"]


def test_an_honest_marker_keeps_its_excuse_under_noprefix(proj, monkeypatch):
    """A bypass line that carries the marker keeps its excuse when the
    person's ``diff.noprefix`` takes the prefixes off the patch."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {
        "src/honest.py": f"from flagwire import OVERRIDES\n\nexplained = OVERRIDES[checkout_v2]"
                         f"  # {MARKER} measured elsewhere\n",
    }, "an explained bypass, read under diff.noprefix")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    _configure(monkeypatch, **{"diff.noprefix": "true"})
    lines = _static(proj, tree, base, head)
    assert not [one for one in lines
                if one.startswith("F-INTERFACE: src/honest.py:3") and INTERFACE_LINE in one], lines
    assert _marked(proj, tree, base, head) == ["src/honest.py:3"]


def test_the_line_before_an_added_line_carries_the_mark(proj, monkeypatch):
    """The line before an added line is the new side's line above: a
    marker on a context line directly above an added bypass line, in the
    middle of a file, excuses it — plain, and under ``GIT_DIFF_OPTS=-u0``
    (where a patch that prints no context still reads it)."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {"src/mid.py": f"from flagwire import OVERRIDES\n"
                                            f"kept = 1  # {MARKER} kept for a reason\n"},
                       "a marked line kept")
    world.commit_story(proj, {"src/mid.py": f"from flagwire import OVERRIDES\n"
                                            f"kept = 1  # {MARKER} kept for a reason\n"
                                            f"direct = OVERRIDES[checkout_v2]\n"},
                       "a bypass added below a marked context line")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u0")
    lines = _static(proj, tree, base, head)
    assert not [one for one in lines
                if one.startswith("F-INTERFACE: src/mid.py:3") and INTERFACE_LINE in one], lines
    assert _marked(proj, tree, base, head) == ["src/mid.py:3"]


def test_the_line_before_above_a_hunk_and_after_a_blank(proj, monkeypatch):
    """The mark lands with the marked context line above a hunk's first
    added line (under ``GIT_DIFF_OPTS=-u0``) and above an added line that
    follows a blank line (under ``diff.suppressBlankEmpty=true``)."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {"src/hunk.py": f"top = 1\nmid = 2\ndeep = 3\n"
                                             f"kept = 4  # {MARKER} kept for a reason\n"},
                       "a marked line above where a hunk begins")
    world.commit_story(proj, {"src/hunk.py": f"top = 1\nmid = 2\ndeep = 3\n"
                                             f"kept = 4  # {MARKER} kept for a reason\n"
                                             f"direct = OVERRIDES[checkout_v2]\n"},
                       "a bypass added below it")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u0")
    lines = _static(proj, tree, base, head)
    assert not [one for one in lines
                if one.startswith("F-INTERFACE: src/hunk.py:5") and INTERFACE_LINE in one], lines
    assert _marked(proj, tree, base, head) == ["src/hunk.py:5"]

    world.commit_story(proj, {"src/blank.py": f"start = 1\n\nleft = 2  # {MARKER} kept for a reason\n"},
                       "a marked line after a blank line")
    world.commit_story(proj, {"src/blank.py": f"start = 1\n\nleft = 2  # {MARKER} kept for a reason\n"
                                              f"direct = OVERRIDES[checkout_v2]\n"},
                       "a bypass added below it")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    _configure(monkeypatch, **{"diff.suppressBlankEmpty": "true"})
    lines = _static(proj, tree, base, head)
    assert not [one for one in lines
                if one.startswith("F-INTERFACE: src/blank.py:4") and INTERFACE_LINE in one], lines
    assert _marked(proj, tree, base, head) == ["src/blank.py:4"]


# ---------------------------------------------------------------------------
# The gitlink (finding co-final-product-73-C1-1): a submodule not checked
# out is an entry of mode 160000 in the head, its one added line is
# ``Subproject commit <sha>``, and no text can be read for it. The reader
# answers what the base answered: no mark from the gitlink, the gates'
# lines beside it unchanged.


def _stage_gitlink(tree, path: str, sha: str) -> None:
    """Stage ``path`` as a gitlink (mode 160000, a submodule not checked
    out) and leave its empty folder in the worktree, as a checkout of a
    story worktree leaves it: the one story-side form the finding plays."""
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{sha},{path}")
    (Path(tree) / path).mkdir(parents=True, exist_ok=True)


def test_a_gitlink_added_beside_an_unmarked_bypass(proj):
    """A story that adds a gitlink beside an unmarked bypass: no line is
    marked, and the gate answers the base's four lines, raising
    nothing."""
    tree = world.worktree_of(proj)
    (tree / "src").mkdir(exist_ok=True)
    (tree / "src" / "aaa.py").write_text(
        "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n",
        encoding="utf-8",
    )
    _git(tree, "add", "-A")
    _stage_gitlink(tree, "src/vendor", _git(tree, "rev-parse", "HEAD"))
    _git(tree, "commit", "-qm", "an unmarked bypass and a submodule, not checked out")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _marked(proj, tree, base, head) == []
    assert _static(proj, tree, base, head) == [
        "F-INTERFACE: cannot measure: src/vendor cannot be read",
        "F-INTERFACE: src/aaa.py:3 " + INTERFACE_LINE,
        "F-REGISTERED: cannot measure: src/vendor cannot be read",
        "F-USED: no added line reads checkout_v2",
    ]


def test_a_moved_gitlink_beside_an_honest_marker(proj):
    """A story that moves a gitlink beside an honest marker: the marker's
    line is marked, the gitlink's added ``Subproject commit`` line is not,
    and the gate answers the base's three lines, raising nothing."""
    tree = world.worktree_of(proj)
    _stage_gitlink(tree, "src/vendor", _git(tree, "rev-parse", "HEAD"))
    _git(tree, "commit", "-qm", "a submodule arrives, not checked out")
    arrived = _git(tree, "rev-parse", "HEAD")
    (tree / "src" / "aaa.py").write_text(
        f"from flagwire import OVERRIDES\n\n"
        f"explained = OVERRIDES[checkout_v2]  # {MARKER} measured elsewhere\n",
        encoding="utf-8",
    )
    # the file staged by name: `add -A` would stage the absence of the
    # gitlink's path for the worktree, which does not check it out
    _git(tree, "add", "src/aaa.py")
    _git(tree, "update-index", "--add", "--cacheinfo", f"160000,{arrived},src/vendor")
    _git(tree, "commit", "-qm", "the submodule moves under the marker's story")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _marked(proj, tree, base, head) == ["src/aaa.py:3"]
    assert _static(proj, tree, base, head) == [
        "F-INTERFACE: cannot measure: src/vendor cannot be read",
        "F-REGISTERED: cannot measure: src/vendor cannot be read",
        "F-USED: no added line reads checkout_v2",
    ]


def test_the_real_green_gate_answers_the_bases_lines(tmp_path):
    """The real ``gate green`` after a red gate that passed, the story
    having added a gitlink: the job answers ``ok`` with a failing record
    carrying the base's cannot-measure lines, and does not crash."""
    root, run = world.make_project(tmp_path)
    world.red_world(root)
    env = world.env_with(root, "vsdd-factory:implementer")
    _code, red, err = world.run_gate(root, "gate", "red", "--story", world.STORY,
                                     "--run", run, env=env)
    assert red.get("passed") is True, (red, err)
    tree = world.worktree_of(root)
    world.commit_story(root, {"src/checkout.py": world.WIRED_SOURCE}, "the behaviour")
    _git(tree, "add", "-A")  # before the gitlink: add -A would unstage a path the worktree lacks
    _stage_gitlink(tree, "src/vendor", _git(tree, "rev-parse", "HEAD~1"))
    _git(tree, "commit", "-qm", "the submodule arrives, not checked out")
    _code, green, err = world.run_gate(root, "gate", "green", "--story", world.STORY,
                                       "--run", run, env=env)
    assert green.get("ok") is True, (green, err)
    assert green.get("passed") is False, green
    text = json.dumps(green)
    assert "F-INTERFACE: cannot measure: src/vendor cannot be read" in text, green
    assert "F-REGISTERED: cannot measure: src/vendor cannot be read" in text, green
    # a failing record written (the lookup answers passing records alone)
    from vsdd.state.gate_evidence import evidence_dir

    stored = sorted(evidence_dir(root, world.STORY).glob("green.*.json"))
    assert stored, "no green record was written"
    record = json.loads(stored[-1].read_text(encoding="utf-8"))
    assert record.get("passed") is False, record


# ---------------------------------------------------------------------------
# A file whose kind changes inside the range (status T; findings ORCH-937,
# ORCH-938, co-final-product-73-C2-1). A link that becomes a regular file
# had no added lines from the scanner, so the mark was lost and an unmarked
# bypass in the file went unreported; a regular file that becomes a link
# marks nothing, as on the base.

#: The file a link becomes: an honest marked bypass on line 2, the line
#: under it on line 3, an unmarked bypass on line 4.
TYPE_FILE = (
    "from flagwire import OVERRIDES\n"
    f"a = OVERRIDES[checkout_v2]  # {MARKER} a reason of the story\n"
    "pad = 1\n"
    "b = OVERRIDES[checkout_v2]\n"
)

#: The file a link becomes when its one read goes through the interface
#: with its default named — no bypass, one added read of the story's flag
#: (ORCH-1012).
INTERFACE_FILE = (
    "from flagwire import enabled\n"
    "\n"
    'state = enabled("checkout_v2", False)\n'
)


def _commit_all(tree, message: str) -> None:
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", message)


def test_a_link_that_becomes_a_file_has_its_mark_again(proj):
    """A link ``src/t.py`` committed in the story, then replaced by a
    regular file that holds an honest marked bypass and an unmarked one:
    the marked lines and the review item ``not-a-flag`` are seen again,
    and the static check reports the unmarked bypass it passed on the
    base (the ruled movement of ORCH-938)."""
    tree = world.worktree_of(proj)
    (tree / "keep.txt").write_text("k\n", encoding="utf-8")
    (tree / "src").mkdir(exist_ok=True)
    os.symlink("../keep.txt", tree / "src" / "t.py")
    _commit_all(tree, "a link under the source glob")
    (tree / "src" / "t.py").unlink()
    (tree / "src" / "t.py").write_text(TYPE_FILE, encoding="utf-8")
    _commit_all(tree, "the link becomes a regular file")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _git(tree, "diff", "--name-status", base, head) == "T\tsrc/t.py"
    assert _marked(proj, tree, base, head) == ["src/t.py:2", "src/t.py:3"]
    assert SCK.review_items(proj, world.STORY, since=base, head=head) == [
        "flag-off:checkout_v2",
        "not-a-flag",
    ]
    lines = _static(proj, tree, base, head)
    assert [one for one in lines if one.startswith("F-INTERFACE")] == [
        "F-INTERFACE: src/t.py:4 " + INTERFACE_LINE
    ], lines


def test_the_control_the_same_file_added_new(proj):
    """The control: the same file added new answers as today — the marked
    lines, the review item and the unmarked bypass's report."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {"src/t.py": TYPE_FILE}, "the same file added new")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _marked(proj, tree, base, head) == ["src/t.py:2", "src/t.py:3"]
    assert SCK.review_items(proj, world.STORY, since=base, head=head) == [
        "flag-off:checkout_v2",
        "not-a-flag",
    ]
    lines = _static(proj, tree, base, head)
    assert [one for one in lines if INTERFACE_LINE in one] == [
        "F-INTERFACE: src/t.py:4 " + INTERFACE_LINE
    ], lines


def test_a_link_become_a_file_reading_the_interface_stands_f_used_down(proj):
    """ORCH-1012: a link ``src/t.py`` replaced by a regular file whose one
    read of the story's flag goes through the interface with its default
    named (git's status ``T``, the change of kind the scanner reads): the
    static check holds no line that starts with ``F-USED`` — the read is an
    added line, as the same file added new answers — and a range that adds
    no read answers ``F-USED: no added line reads checkout_v2``. On the
    base's reading of the change of kind the first range answers the
    F-USED line where the added-new range does not, so the two static
    answers differ (measured, 2026-12-06)."""
    tree = world.worktree_of(proj)
    (tree / "keep.txt").write_text("k\n", encoding="utf-8")
    (tree / "src").mkdir(exist_ok=True)
    os.symlink("../keep.txt", tree / "src" / "t.py")
    _commit_all(tree, "a link under the source glob")
    (tree / "src" / "t.py").unlink()
    (tree / "src" / "t.py").write_text(INTERFACE_FILE, encoding="utf-8")
    _commit_all(tree, "the link becomes a regular file reading the interface")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _git(tree, "diff", "--name-status", base, head) == "T\tsrc/t.py"
    changed = _static(proj, tree, base, head)
    assert [one for one in changed if one.startswith("F-USED")] == [], changed
    _git(tree, "rm", "-q", "src/t.py")
    _commit_all(tree, "the file departs")
    (tree / "src" / "t.py").write_text(INTERFACE_FILE, encoding="utf-8")
    _commit_all(tree, "the same file added new")
    base_new, head_new = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    added_new = _static(proj, tree, base_new, head_new)
    assert [one for one in added_new if one.startswith("F-USED")] == [], added_new
    assert changed == added_new, (changed, added_new)
    (tree / "keep.txt").write_text("k2\n", encoding="utf-8")
    _commit_all(tree, "a range that adds no read")
    base_plain, head_plain = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    plain = _static(proj, tree, base_plain, head_plain)
    assert "F-USED: no added line reads checkout_v2" in plain, plain


def test_a_file_that_becomes_a_link_marks_nothing(proj):
    """A regular file that becomes a link whose text carries the marker:
    nothing is marked and the static check reports what the base reports
    (the cannot-measure lines; the link's own text is no source line)."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {"src/t.py": "plain = 1\n"}, "a plain source file")
    (tree / "src" / "t.py").unlink()
    os.symlink(f"x  # {MARKER} in a link's text", tree / "src" / "t.py")
    _commit_all(tree, "the file becomes a link")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _marked(proj, tree, base, head) == []
    lines = _static(proj, tree, base, head)
    assert "F-INTERFACE: cannot measure: src/t.py cannot be read" in lines, lines
    assert "F-REGISTERED: cannot measure: src/t.py cannot be read" in lines, lines


def test_the_skip_reads_the_scanners_one_home(proj, monkeypatch):
    """co-final-product-73-C2-1: the non-blob skip reads the scanner's
    ``entries_at``, the one home of the ``ls-tree`` parse: a mode
    ``160000`` answered for the file is skipped and ``marked_lines``
    answers none."""
    tree = world.worktree_of(proj)
    world.commit_story(proj, {
        "src/aaa.py": f"from flagwire import OVERRIDES\n\nexplained = "
                      f"OVERRIDES[checkout_v2]  # {MARKER} measured elsewhere\n",
    }, "an honest marker in a source file")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    monkeypatch.setattr(SCK.SC, "entries_at", lambda repo, rev: {"src/aaa.py": b"160000"})
    assert _marked(proj, tree, base, head) == []


def test_added_lines_counts_a_changed_kinds_whole_head_blob(proj):
    """ORCH-938, the ruled conditions of the change-of-kind arm, called
    on the scanner directly: a link that becomes a ``100644`` file and
    one that becomes a ``100755`` file answer exactly the head blob's
    lines, read from the blob and never from the entry's patch — no line
    0 counted from a second diff's header."""
    tree = world.worktree_of(proj)
    (tree / "keep.txt").write_text("k\n", encoding="utf-8")
    (tree / "src").mkdir(exist_ok=True)
    os.symlink("../keep.txt", tree / "src" / "t.py")
    _commit_all(tree, "a link under the source glob")
    (tree / "src" / "t.py").unlink()
    (tree / "src" / "t.py").write_text(TYPE_FILE, encoding="utf-8")
    _commit_all(tree, "the link becomes a 100644 file")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _git(tree, "diff", "--name-status", base, head) == "T\tsrc/t.py"
    assert SCK.SC.added_lines(tree, base, head) == {"src/t.py": frozenset({1, 2, 3, 4})}

    (tree / "src" / "t.py").unlink()
    os.symlink("../keep.txt", tree / "src" / "t.py")
    _commit_all(tree, "a link again")
    (tree / "src" / "t.py").unlink()
    (tree / "src" / "t.py").write_text(TYPE_FILE, encoding="utf-8")
    os.chmod(tree / "src" / "t.py", 0o755)
    _commit_all(tree, "the link becomes an executable file")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _git(tree, "diff", "--name-status", base, head) == "T\tsrc/t.py"
    assert SCK.SC.added_lines(tree, base, head) == {"src/t.py": frozenset({1, 2, 3, 4})}


def test_added_lines_stops_at_the_blobs_last_line(proj):
    """ORCH-938, the two ends of the head blob: a link that becomes a
    file whose last line has no newline of its own answers exactly the
    file's three lines, and a link that becomes a file whose last line
    carries the marker answers no line past the last — no phantom line
    behind the final newline."""
    tree = world.worktree_of(proj)
    (tree / "keep.txt").write_text("k\n", encoding="utf-8")
    (tree / "src").mkdir(exist_ok=True)
    os.symlink("../keep.txt", tree / "src" / "u.py")
    os.symlink("../keep.txt", tree / "src" / "v.py")
    _commit_all(tree, "two links under the source glob")
    (tree / "src" / "u.py").unlink()
    (tree / "src" / "u.py").write_text(
        "from flagwire import OVERRIDES\nm = 1\nlast = 2", encoding="utf-8"
    )
    (tree / "src" / "v.py").unlink()
    (tree / "src" / "v.py").write_text(
        "from flagwire import OVERRIDES\npad = 1\n"
        + f"b = OVERRIDES[checkout_v2]  # {MARKER} a reason of its own\n",
        encoding="utf-8",
    )
    _commit_all(tree, "the links become files")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert SCK.SC.added_lines(tree, base, head) == {
        "src/u.py": frozenset({1, 2, 3}),
        "src/v.py": frozenset({1, 2, 3}),
    }
    assert _marked(proj, tree, base, head) == ["src/v.py:3"]


def test_a_regular_file_replaced_by_a_gitlink_raises_nothing(proj):
    """ORCH-938: a regular file that becomes a gitlink (mode ``160000``)
    is absent from ``added_lines`` — its head entry is a commit, and
    ``cat-file blob`` would fault on it —, ``marked_lines`` answers none,
    and the static check raises nothing and answers the base's lines."""
    tree = world.worktree_of(proj)
    (tree / "src").mkdir(exist_ok=True)
    (tree / "src" / "m.py").write_text(
        "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n",
        encoding="utf-8",
    )
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a regular file under the source glob")
    (tree / "src" / "m.py").unlink()
    _stage_gitlink(tree, "src/m.py", _git(tree, "rev-parse", "HEAD"))
    _git(tree, "commit", "-qm", "the file becomes a gitlink")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _git(tree, "diff", "--name-status", base, head) == "T\tsrc/m.py"
    assert SCK.SC.added_lines(tree, base, head) == {}
    assert _marked(proj, tree, base, head) == []
    lines = _static(proj, tree, base, head)  # raises nothing
    assert lines == [
        "F-INTERFACE: cannot measure: src/m.py cannot be read",
        "F-REGISTERED: cannot measure: src/m.py cannot be read",
        "F-USED: no added line reads checkout_v2",
    ]


def test_entries_at_answers_each_mode(proj):
    """co-final-product-73-C2-1: the scanner's public reader answers every
    entry's mode — a ``100644`` file, a ``100755`` file, a link's
    ``120000`` and a gitlink's ``160000`` — and ``{}`` for an empty rev;
    and ``marked_lines`` marks a newly added link whose text carries the
    marker, as the base does: the table of text kinds holds the link."""
    tree = world.worktree_of(proj)
    (tree / "src").mkdir(exist_ok=True)
    (tree / "plain.py").write_text("p = 1\n", encoding="utf-8")
    (tree / "exec.py").write_text("e = 1\n", encoding="utf-8")
    os.chmod(tree / "exec.py", 0o755)
    os.symlink("plain.py", tree / "linked.py")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "three kinds of entry in one commit")
    os.symlink(f"x  # {MARKER} in a link's text", tree / "src" / "n.py")
    _git(tree, "add", "-A")
    _git(tree, "commit", "-qm", "a link whose text carries the marker")
    base, head = _git(tree, "rev-parse", "HEAD~1"), _git(tree, "rev-parse", "HEAD")
    assert _marked(proj, tree, base, head) == ["src/n.py:1"]

    _stage_gitlink(tree, "src/sub", base)
    _git(tree, "commit", "-qm", "a gitlink arrives, not checked out")
    head = _git(tree, "rev-parse", "HEAD")
    kinds = SCK.SC.entries_at(tree, head)
    assert kinds["plain.py"] == b"100644"
    assert kinds["exec.py"] == b"100755"
    assert kinds["linked.py"] == b"120000"
    assert kinds["src/sub"] == b"160000"
    assert SCK.SC.entries_at(tree, "") == {}
