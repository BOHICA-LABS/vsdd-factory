"""The tie of ORCH-424's round: the rule's git table and the family table.

``hooks/families.py`` is the one home of the command families; the rule's
``GIT`` table and ``FAMILY`` map must answer to it for the write family
``git-commit``: every verb the family names has a row in ``GIT`` whose
family is ``git-commit``, and every such row is approved only while
``merge-guard`` judges the call. A verb added to the family without a row
fails the first half; a row approved unjudged fails the second. Measured on
99da6fec (2026-12-04): on that base the family's ``rm``, ``mv`` and
``restore`` have no rows in the rule's table and this tie is red.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_auto_allow_rows import (
    FACTORIES,
    ROW,
    _install_standin,
    make_case_project,
)
from vsdd.hooks import families as FM
from vsdd.rules import auto_allow

CALLER = "vsdd-factory:test-writer"

#: The call of each family verb on a file of the story worktree: the shape
#: the methods teach, one verb a call. A verb a later unit adds to the
#: family is called in the generic shape of the last line.
TARGETS = {
    "add": "add -A",
    "commit": "commit -m tie",
    "rm": "rm -q -f src/lib.rs",
    "mv": "mv src/lib.rs src/lib2.rs",
    "restore": "restore src/lib.rs",
}


def test_every_family_write_verb_has_a_judged_row(tmp_path, monkeypatch):
    """The tie: the family's write verbs, the rule's rows and the judging.

    Every verb ``hooks/families.py`` names for ``git-commit`` has a row in
    ``vsdd.rules.auto_allow.GIT`` whose ``FAMILY`` entry is ``git-commit``
    (a verb the family gains without a row fails here), and every such row
    needs ``merge-guard``: through the real hook runner, the verb's call on
    a file of the story worktree gets the permit while ``merge-guard``
    judges, and none when it does not."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    named = set(FM.VERBS["git-commit"])
    rows = {
        verb
        for verb, family in auto_allow.FAMILY.items()
        if family == "git-commit" and verb in auto_allow.GIT
    }
    missing = named - rows
    assert not missing, f"family verbs without a judged GIT row: {sorted(missing)}"
    root, worktree = make_case_project(tmp_path, "core")
    for verb in sorted(named):
        rest = TARGETS.get(verb, f"{verb} src/lib.rs")
        command = f"git -C '{worktree}' {rest}"
        judged = _decision(root, command, '["merge-guard"]')
        assert judged is not None and judged[0] == "allow", (verb, judged)
        unjudged = _decision(root, command, "[]")
        assert unjudged is None, (verb, unjudged)


def test_empty_operand_is_no_literal_path():
    """The empty operand is refused by the rule's own line, not by a swallowed
    error (fix-git-write-rows-C2-3): without the empty check standing first,
    ``operand[0]`` raises IndexError for it and ``check`` answers none only by
    accident. ``pending`` is a required list (fix-git-write-rows-r2-C2-2):
    every caller of the rule gathers the operands of one command."""
    assert auto_allow._literal_path("rm", "", "/x", []) is False


def test_backslash_reads_as_a_pattern(tmp_path):
    """git's glob set is four characters wide, the backslash among them
    (fix-git-write-rows-r2-C1-2): a pathspec that holds one reads as a
    wildmatch pattern — ``restore 'src/l\\ib.rs'`` restores ``src/lib.rs`` —
    never as the one literal path the row approves. The operand here resolves
    to a file that exists on the disk, so the answer turns on the backslash
    check alone: the same file without one in its name passes
    (fix-git-write-rows-r2-C2-2)."""
    existing = tmp_path / "lib.rs"
    existing.write_text("fn main() {}\n", encoding="utf-8")
    pending: list = []
    assert auto_allow._literal_path(
        "restore", "src/l\\ib.rs", str(existing), pending
    ) is False
    assert pending == []
    # the same file without a backslash in its name passes on the disk's answer
    assert auto_allow._literal_path(
        "restore", "lib.rs", str(existing), pending
    ) is True
    assert pending == []
    # a path absent from the disk is handed to the index reading instead
    absent = tmp_path / "absent.rs"
    assert auto_allow._literal_path(
        "restore", "absent.rs", str(absent), pending
    ) is True
    assert pending == [(str(absent), "held")]


def test_restore_of_a_folder_in_the_index_alone_answers_none(tmp_path, monkeypatch):
    """``restore`` of a folder that lives only in the index gets no permit
    (fix-git-write-rows-r2-C1-1): the folder check read the disk while git's
    restore reads the index, so a folder deleted from disk passed as 'a path
    that does not exist' and ``restore -S -W`` of it dropped the staged
    versions of every file under it. The index overlaid with ``HEAD``'s tree
    answers now: the operand passes only when the reading holds exactly one
    entry with its path — the deleted file keeps its permit, the folder loses
    it, and a folder of one staged file is still a folder (the equality of
    the one entry with the operand, fix-git-write-rows-r2-C2-2)."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' restore src/gone",
        f"git -C '{worktree}' restore -S -W src/gone",
        f"git -C '{worktree}' restore --staged src/gone",
        f"git -C '{worktree}' restore -S -W src/one",
        f"git -C '{worktree}' restore --staged src/one",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    permitted = _decision(
        root, f"git -C '{worktree}' restore src/lib.rs", '["merge-guard"]'
    )
    assert permitted is not None and permitted[0] == "allow"
    (worktree / "src" / "lib.rs").unlink()
    deleted = _decision(
        root, f"git -C '{worktree}' restore src/lib.rs", '["merge-guard"]'
    )
    assert deleted is not None and deleted[0] == "allow", deleted
    removed = _decision(
        root, f"git -C '{worktree}' rm -q -f src/gone/g.rs", '["merge-guard"]'
    )
    assert removed is not None and removed[0] == "allow", removed


def test_the_undo_of_the_rm_row_answers_allow_again(tmp_path, monkeypatch):
    """The four forms the second pass narrowed (fix-git-write-rows-r2-C2-1):
    after ``git rm -q src/rmd.rs`` the restore of the file answers allow at
    every spelling — ``HEAD``'s tree answers what the index alone cannot —
    and the old name after ``git mv`` keeps its permit. The undo restores
    exactly the one file and nothing is lost."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _git(["git", "rm", "-q", "src/rmd.rs"], worktree)
    _git(["git", "mv", "src/old.rs", "src/new.rs"], worktree)
    for command in (
        f"git -C '{worktree}' restore --staged src/rmd.rs",
        f"git -C '{worktree}' restore -S -W src/rmd.rs",
        f"git -C '{worktree}' restore src/rmd.rs",
        f"git -C '{worktree}' restore --staged src/old.rs",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)


def test_rm_of_a_deleted_file_keeps_its_permit_and_a_folder_gets_none(
    tmp_path, monkeypatch
):
    """``rm`` of a path absent from the disk is read the way ``restore`` is
    (fix-git-write-rows-r2-C1-1 part 3): the deleted file keeps its permit
    (one entry of the index overlaid with ``HEAD``'s tree), a folder that
    lives only in the index gets none for either spelling — git refuses both
    with exit 128, so nothing would run — and ``restore`` of the deleted
    file answers allow beside them."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' rm -q src/del.rs",
        f"git -C '{worktree}' rm --cached src/del.rs",
        f"git -C '{worktree}' restore src/del.rs",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)
    for command in (
        f"git -C '{worktree}' rm --cached src/gone",
        f"git -C '{worktree}' rm -q -f src/gone",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command


def test_a_folder_head_holds_under_a_files_name_answers_none(tmp_path, monkeypatch):
    """A folder ``HEAD`` holds where the index holds a file of that name and
    the disk nothing gets no permit (fix-git-write-rows-r2-C1-1 part 1): the
    reading with ``--with-tree=HEAD`` answers three entries — the staged file
    and the two of ``HEAD``'s folder — and several entries are no permit,
    though git would write the folder back whole."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _git(["git", "rm", "-r", "-q", "--cached", "src/y"], worktree)
    shutil.rmtree(worktree / "src" / "y")
    (worktree / "src" / "y").write_text("a file\n", encoding="utf-8")
    _git(["git", "add", "src/y"], worktree)
    (worktree / "src" / "y").unlink()
    for command in (
        f"git -C '{worktree}' restore -S -W src/y",
        f"git -C '{worktree}' restore --staged src/y",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command


def test_an_operand_on_the_disk_is_read_from_the_disk(tmp_path, monkeypatch):
    """A named limit of the git form (fix-git-write-rows-r2-C1-1 part 2,
    settled for 1.0): an operand that exists on the disk is read from the
    disk, so where the index holds a folder under a file's name — ``src/x``
    here, an untracked file where ``src/x/a.rs`` sits staged — ``restore`` of
    it answers allow and acts on the folder's entries. This test pins the
    measured answer: a later change of it is a change of the limit, not an
    accident."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' restore src/x",
        f"git -C '{worktree}' restore -S -W src/x",
        f"git -C '{worktree}' restore --staged src/x",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)


def test_a_gitlink_is_a_named_limit_of_the_reading(tmp_path, monkeypatch):
    """A submodule's committed entry — a gitlink, mode 160000 — whose folder
    never stands on the disk reads as the one entry the index overlaid with
    ``HEAD``'s tree holds for its path, so the restores and the two ``rm``
    forms answer allow (fix-git-write-rows-r3-C1-1). This pins the measured
    answer as a NAMED LIMIT of the git form, not an accident: the reading
    could refuse the gitlink by its entry's mode, but ``ls-files`` carries a
    mode beside ``--with-tree=HEAD`` only through ``--format``, and that
    option needs git 2.38 while the product's floor is the git 2.34.1 of the
    git-floor job (rewrite/spec/packaging/ci.md) — the mode check would turn
    every reading on the floor into a refusal. A later change of the answer
    here is a change of the limit, not an accident."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' restore src/sub",
        f"git -C '{worktree}' restore --staged src/sub",
        f"git -C '{worktree}' restore -S -W src/sub",
        f"git -C '{worktree}' rm --cached src/sub",
        f"git -C '{worktree}' rm -q src/sub",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)


def test_a_tracked_symlink_reads_as_itself(tmp_path, monkeypatch):
    """The reading asks the operand's own path and never its realpath
    (fix-git-write-rows-r3-C1-2): a tracked symbolic link whose target is
    missing is the one entry of the index overlaid with ``HEAD``'s tree for
    its own name — git counts the link itself as a file — so ``rm
    --cached``, ``rm -q -f`` and ``restore`` of it answer allow as they did
    before the reading stood. An operand whose parent folders descend
    through a symbolic link gets none: the index holds no path by that text
    and git refuses such a pathspec, so ``restore`` of ``link-dir/a.rs`` —
    on the disk only through the link — and of ``link-dir/d.rs`` (deleted
    from the disk, still in the index) answer none, and ``rm --cached`` and
    ``rm -q`` beside them. A symbolic link made for the call, untracked, to
    a file of the worktree reads from the disk, as the named limit says."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' rm --cached link-dang",
        f"git -C '{worktree}' rm -q -f link-dang",
        f"git -C '{worktree}' restore link-dang",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)
    for command in (
        f"git -C '{worktree}' restore link-dir/a.rs",
        f"git -C '{worktree}' restore link-dir/d.rs",
        f"git -C '{worktree}' rm --cached link-dir/a.rs",
        f"git -C '{worktree}' rm -q link-dir/d.rs",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    (worktree / "link-now").symlink_to("src/lib.rs")
    linked = _decision(
        root, f"git -C '{worktree}' rm -q -f link-now", '["merge-guard"]'
    )
    assert linked is not None and linked[0] == "allow", linked


def test_the_reading_answers_none_when_a_name_is_not_utf8(tmp_path, monkeypatch):
    """A name in the reading's answer that is no UTF-8 — a committed
    ``src/bad/x\\xff.rs`` whose folder is gone from the disk — arrives
    escaped in octal under ``core.quotePath`` and is read into its own
    bytes: the reading of the name itself answers True, the reading of its
    folder answers none (more than one entry under it), and through the hook
    ``restore -S -W src/bad`` answers none with no ``rule.error`` logged —
    the none is the rule's own answer, never an error the runner swallows
    (fix-git-write-rows-r2-C2-2, fix-git-write-rows-r3-C2-3,
    fix-git-write-rows-r4-C1-4)."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    if not _bad_entry_is_staged(worktree):
        pytest.skip(
            "the file system refuses src/bad/x<0xff>.rs (macOS: Errno 92,"
            " Illegal byte sequence): the fixture left the entry out"
        )
    decision = _decision(
        root, f"git -C '{worktree}' restore -S -W src/bad", '["merge-guard"]'
    )
    assert decision is None, decision
    errors = [
        line for line in (root / ".factory" / "events").glob("*")
        if "rule.error" in line.read_text(encoding="utf-8")
    ]
    assert not errors, errors
    from vsdd.hooks.model import Ctx

    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root)},
        {"VSDD_FACTORY_ROOT": str(root)},
        "gate",
        str(root),
    )
    assert auto_allow._one_index_entries(
        [os.fsdecode(b"src/bad/x\xff.rs")], str(worktree), ctx
    ) is True
    # one reading a context: the folder's own reading on a fresh budget
    folder_ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root)},
        {"VSDD_FACTORY_ROOT": str(root)},
        "gate",
        str(root),
    )
    assert auto_allow._one_index_entries(["src/bad"], str(worktree), folder_ctx) is False


def _refusing_index_standin(tmp_path, monkeypatch):
    """Put a stand-in ``git`` first on the path that fails the fixture's
    one ``update-index --index-info`` call as a refusing git would — exit
    1, git's complaint on its stderr — every other call passed through."""
    real_git = shutil.which("git")
    refusing = tmp_path / "refusing-git"
    refusing.mkdir()
    standin = refusing / "git"
    standin.write_text(
        "#!/bin/sh\n"
        "for arg in \"$@\"; do\n"
        "    case \"$arg\" in\n"
        "    --index-info) printf '%s\\n' \"git: the name is no UTF-8:"
        " refused\" >&2; exit 1 ;;\n"
        "    esac\n"
        "done\n"
        f"exec {real_git} \"$@\"\n",
        encoding="utf-8",
    )
    standin.chmod(0o755)
    monkeypatch.setenv("PATH", str(refusing) + os.pathsep + os.environ["PATH"])


def test_the_way_out_when_the_index_refuses_the_name(tmp_path, monkeypatch):
    """The way out, built so that one hosted run decides: a git that
    refuses the fixture's one index call — a stand-in on the path that
    fails the ``update-index --index-info`` as a refusing git would, every
    other call passed through, with the platform held at ``darwin`` as the
    runner's is — leaves that one entry out: the fixture answers its two
    paths as ever, the entry is absent from the index while the worktree's
    other staged entries stand, and the skip's condition of the tests that
    read src/bad reads False — asserted here, never played."""
    _refusing_index_standin(tmp_path, monkeypatch)
    monkeypatch.setattr(sys, "platform", "darwin")
    root, worktree = _git_story_project(tmp_path)
    assert (worktree / "src" / "lib.rs").exists()
    assert (root / ".factory" / "factory.toml").exists()
    listed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=str(worktree),
        check=True,
        capture_output=True,
    ).stdout
    assert b"src/bad" not in listed, listed
    assert b"src/gone/g.rs\x00" in listed, listed
    assert b"src/sub\x00" in listed, listed
    assert not _bad_entry_is_staged(worktree)


def test_a_refused_index_call_off_macos_raises(tmp_path, monkeypatch):
    """Off macOS the way out is not taken: a fixture whose one index call
    is refused on this machine raises with git's stderr, so a broken
    fixture is a failure and never a skip (the round's C1-2)."""
    _refusing_index_standin(tmp_path, monkeypatch)
    monkeypatch.setattr(sys, "platform", "linux")
    with pytest.raises(RuntimeError, match="no UTF-8"):
        _git_story_project(tmp_path)


def test_an_operand_through_a_linked_folder_and_out_answers_none(
    tmp_path, monkeypatch
):
    """An operand spelled into a linked folder and back out with ``..`` gets
    no permit (fix-git-write-rows-r3-C2-1): the rule reads the operand by the
    text git acts on — the normalized spelling, ``top`` here — while git's
    own answer still names the whole folder, so ``restore`` of
    ``link-dir/../top`` would discard the staged and unstaged changes of
    every file under ``top``, ``mv`` would move the folder whole and
    ``rm --cached`` would run over its entries; and an operand whose
    realpath differs from the realpath of its own normalized text gets none
    by the one equality, asked directly. The controls read as before: a
    tracked dangling link and an untracked link to a file of the worktree
    are files of their own name."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' restore link-dir/../top",
        f"git -C '{worktree}' restore -S -W link-dir/../top",
        f"git -C '{worktree}' restore --staged link-dir/../top",
        f"git -C '{worktree}' mv link-dir/../top top2",
        f"git -C '{worktree}' rm --cached link-dir/../top",
        f"git -C '{worktree}' restore link-dir/../lib.rs",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    for command in (
        f"git -C '{worktree}' rm --cached link-dang",
        f"git -C '{worktree}' restore link-dang",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)
    (worktree / "link-now").symlink_to("src/lib.rs")
    linked = _decision(
        root, f"git -C '{worktree}' rm -q -f link-now", '["merge-guard"]'
    )
    assert linked is not None and linked[0] == "allow", linked
    from vsdd.hooks.model import Ctx

    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root)},
        {"VSDD_FACTORY_ROOT": str(root)},
        "gate",
        str(root),
    )
    operands = [(
        "link-dir/../src/lib.rs",
        os.path.join(str(worktree), "src", "src", "lib.rs"),
        os.path.join(str(worktree), "src", "lib.rs"),
    )]
    assert auto_allow._literal_operands(
        "restore", operands, str(worktree), ctx
    ) is False


def test_the_asked_fence_holds_the_operand_inside(tmp_path, monkeypatch):
    """An operand whose normalized text climbs out of the worktree gets no
    permit (fix-git-write-rows-r3-C2-2): ``git`` refuses such a pathspec with
    exit 128 — ``... is outside repository`` — and the fence of the git form
    refuses it first, ``restore`` and ``rm`` of
    ``link-dir/../../readme.md`` beside ``status`` of ``link-dir/../..``,
    whose text spells the worktree's parent."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}' restore link-dir/../../readme.md",
        f"git -C '{worktree}' rm -q -f link-dir/../../readme.md",
        f"git -C '{worktree}' status link-dir/../..",
    ):
        assert _decision(
            root, command, '["merge-guard"]', caller="vsdd-factory:implementer"
        ) is None, command


def test_a_file_and_folder_under_one_name_conflict_answers_none(
    tmp_path, monkeypatch
):
    """Where the index or ``HEAD`` and the disk hold a file and a folder under
    one name, the operand of a write verb is no literal path of a file any
    more and gets no permit (ORCH-602): the restore of a file under a staged
    file's name drops the staged file from the index, the restore or
    ``rm --cached`` of a file under an untracked disk file's name deletes
    that file, and an ``mv`` onto a name the index still holds writes the
    held entry over — each more than the one file the row approves. A file
    whose every entry is its own keeps its permit beside them."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    # a staged file src/y where HEAD holds the folder src/y
    _git(["git", "rm", "-r", "-q", "--cached", "src/y"], worktree)
    shutil.rmtree(worktree / "src" / "y")
    (worktree / "src" / "y").write_text("a file\n", encoding="utf-8")
    _git(["git", "add", "src/y"], worktree)
    (worktree / "src" / "y").unlink()
    for command in (
        f"git -C '{worktree}' restore --staged src/y/a.rs",
        # an untracked file src/x where the index holds the staged folder src/x
        f"git -C '{worktree}' restore src/x/a.rs",
        f"git -C '{worktree}' rm --cached src/x/a.rs",
        # a tracked file deleted from the disk, under the name the mv writes
        f"git -C '{worktree}' mv src/lib.rs src/del.rs",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    kept = _decision(root, f"git -C '{worktree}' restore src/lib.rs",
                     '["merge-guard"]')
    assert kept is not None and kept[0] == "allow", kept
    # the staged restore whose operand stands on the disk — the disk holds
    # the folder src/y with an untracked a.rs under HEAD's folder and the
    # index's staged file src/y: the parent check runs for it too
    # (fix-git-write-rows-r4-C1-2)
    (worktree / "src" / "y").mkdir()
    (worktree / "src" / "y" / "a.rs").write_text("untracked\n", encoding="utf-8")
    for command in (
        f"git -C '{worktree}' restore --staged src/y/a.rs",
        # the destination a folder the index alone holds: the free check
        # looks under the name as well (fix-git-write-rows-r4-C1-2)
        f"git -C '{worktree}' mv src/lib.rs src/gone",
        f"git -C '{worktree}' mv src/lib.rs src/one",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    staged_kept = _decision(
        root, f"git -C '{worktree}' restore --staged src/lib.rs",
        '["merge-guard"]')
    assert staged_kept is not None and staged_kept[0] == "allow", staged_kept
    renamed = _decision(root, f"git -C '{worktree}' mv src/lib.rs src/new9.rs",
                        '["merge-guard"]')
    assert renamed is not None and renamed[0] == "allow", renamed


def test_the_reading_is_one_git_process_for_the_whole_call(tmp_path, monkeypatch):
    """The budget of the hooks (ORCH-550): the reading of the index runs
    through hooks/gitfs.py::``git`` and nothing else, ONE subprocess for all
    the operands of one call that need it — a ``restore`` of two files absent
    from the disk starts one git process and answers allow — and the rule
    module imports no ``subprocess`` of its own."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _git(["git", "rm", "-q", "src/rmd.rs"], worktree)
    _git(["git", "rm", "-q", "src/old.rs"], worktree)
    from vsdd.hooks import gitfs

    calls: list = []
    real = gitfs.git

    def counted(ctx, args, cwd):
        calls.append(tuple(str(word) for word in args))
        return real(ctx, args, cwd)

    monkeypatch.setattr(gitfs, "git", counted)
    decision = _decision(
        root,
        f"git -C '{worktree}' restore --staged src/rmd.rs src/old.rs",
        '["merge-guard"]',
    )
    assert decision is not None and decision[0] == "allow", decision
    assert len(calls) == 1, calls
    assert "ls-files" in calls[0] and "--with-tree=HEAD" in calls[0]


def test_a_rename_to_a_new_name_keeps_its_permit(tmp_path, monkeypatch):
    """A rename whose new name nobody holds costs the reading once a command
    (fix-git-write-rows-r4-C1-3): the single rename, two renames joined in
    one command and a rename beside a restore of a deleted file answer
    allow, ONE git process for the command — the reading of every
    write-verb call's pending operands is the command's own, kept on the
    context for this rule's check, so the second call of the command rides
    the first call's answer."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _git(["git", "rm", "-q", "src/rmd.rs"], worktree)
    from vsdd.hooks import gitfs

    calls: list = []
    real = gitfs.git

    def counted(ctx, args, cwd):
        calls.append(tuple(str(word) for word in args))
        return real(ctx, args, cwd)

    monkeypatch.setattr(gitfs, "git", counted)
    for command in (
        f"git -C '{worktree}' mv src/lib.rs src/new1.rs",
        f"git -C '{worktree}' mv src/lib.rs src/new1.rs"
        f" && git -C '{worktree}' mv src/dir/a.rs src/new2.rs",
        f"git -C '{worktree}' mv src/lib.rs src/new1.rs"
        f" && git -C '{worktree}' restore --staged src/rmd.rs",
    ):
        calls.clear()
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)
        assert len(calls) == 1, (command, calls)


def test_quoted_names_are_read_in_bytes(tmp_path, monkeypatch):
    """A name git quotes arrives escaped and is read into its own bytes
    (fix-git-write-rows-r4-C1-4): the committed ``src/dé.rs`` — a byte above
    0x7f under ``core.quotePath`` — and ``src/q"t.rs``, each gone from the
    disk, read as the one held entry of the index overlaid with ``HEAD``'s
    tree, and each answers none as a free ``mv`` destination, the rename
    then writing over the held entry; through the hook the rename onto the
    held name answers none and ``rm --cached`` of it keeps its permit."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    from vsdd.hooks.model import Ctx

    def real_ctx():
        # one reading a context: the budget of the hooks is spent once
        return Ctx(
            {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root)},
            {"VSDD_FACTORY_ROOT": str(root)},
            "gate",
            str(root),
        )

    for name in ("src/dé.rs", 'src/q"t.rs'):
        assert auto_allow._one_index_entries(
            [name], str(worktree), real_ctx()) is True, name
        assert auto_allow._one_index_entries(
            [], str(worktree), real_ctx(), free=[name]) is False, name
    held = _decision(root, f"git -C '{worktree}' rm --cached 'src/dé.rs'",
                     '["merge-guard"]')
    assert held is not None and held[0] == "allow", held
    over = _decision(root, f"git -C '{worktree}' mv src/lib.rs 'src/dé.rs'",
                     '["merge-guard"]')
    assert over is None, over


def test_the_minus_c_folder_agrees_with_git(tmp_path, monkeypatch):
    """A `-C` folder whose chdir and whose text part ways gets no permit
    (fix-git-write-rows-r4-C1-1): the shell reader normalizes the folder's
    text logically — ``src/up/..`` reads as ``src`` — while git's chdir
    follows the linked part ``src/up`` first and the ``..`` then climbs out
    of its target, and the call runs in the worktree's root, where ``top``
    is the folder: the restore discards the changes of every file under it,
    the mv moves it whole. The controls agree with git: through the tracked
    ``link-dir``, whose text carries no ``..``, and through ``-C <wt>/src``,
    whose chdir lands where its text reads."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    for command in (
        f"git -C '{worktree}/src/up/..' restore top",
        f"git -C '{worktree}/src/up/..' restore -S -W top",
        f"git -C '{worktree}/src/up/..' mv top top3",
        f"git -C '{worktree}/src/up/..' rm --cached top",
        f"git -C '{worktree}/src/up-rel/..' restore --staged top",
    # the relative spellings (fix-git-write-rows-r4-C2-1): a relative `-C`
    # text with a `..` in it names a folder the call's own working folder
    # decides, which the reader holds only as text — the guard answers none
    # — while the relative text without a `..` agrees and answers allow
        f"cd '{worktree}/src/up' && git -C .. restore top",
        f"cd '{root}' && git -C .worktrees/S-1.02/src/up/.. restore top",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    for command in (
        f"git -C '{worktree}/link-dir' restore a.rs",
        f"git -C '{worktree}/src' restore --staged lib.rs",
        f"cd '{root}' && git -C .worktrees/S-1.02/src/up restore a.rs",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)


def test_a_second_git_call_of_the_command_gets_none(tmp_path):
    """The budget is spent once (ORCH-550): a reading that finds the budget
    already spent by an earlier git call of the same command gets none, by
    the rule's own line — the helper's ``RuntimeError`` is caught and the
    answer is False, never an error the runner swallows."""
    from vsdd.hooks.model import Ctx

    root, worktree = _git_story_project(tmp_path)
    _git(["git", "rm", "-q", "src/rmd.rs"], worktree)
    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root)},
        {"VSDD_FACTORY_ROOT": str(root)},
        "gate",
        str(root),
    )
    assert auto_allow._one_index_entries(["src/rmd.rs"], str(worktree), ctx) is True
    assert auto_allow._one_index_entries(["src/rmd.rs"], str(worktree), ctx) is False


def test_the_reading_survives_faults_without_raising(tmp_path, monkeypatch):
    """Every fault of the reading answers False without raising
    (fix-git-write-rows-r2-C2-2): the helper raising ``RuntimeError`` (the
    budget), ``TimeoutExpired`` (the 1.5 s), ``OSError`` (git absent) or
    ``UnicodeDecodeError`` (a name in the answer that is no UTF-8 — a
    ``ValueError``, the fault fix-git-write-rows-r3's check measured at a
    committed ``src/bad/x\\xff.rs``), a non-zero exit, and a worktree git
    cannot read at all — the case project's file-backed ``.git``. The
    module's own ``except`` names the helper's exceptions through the module
    that raises them; taking the ``ValueError`` arm out fails the
    ``UnicodeDecodeError`` fault here."""
    from vsdd.hooks import gitfs
    from vsdd.hooks.model import Ctx

    root, worktree = _git_story_project(tmp_path)
    _git(["git", "rm", "-q", "src/rmd.rs"], worktree)
    ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(root)},
        {"VSDD_FACTORY_ROOT": str(root)},
        "gate",
        str(root),
    )
    faults = (
        RuntimeError("a rule may start at most one git subprocess per call"),
        subprocess.TimeoutExpired(cmd="git", timeout=1.5),
        FileNotFoundError(2, "git"),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"),
    )
    for fault in faults:

        def raising(ctx, args, cwd, _fault=fault):
            raise _fault

        monkeypatch.setattr(gitfs, "git", raising)
        assert auto_allow._one_index_entries(
            ["src/rmd.rs"], str(worktree), ctx
        ) is False, type(fault).__name__
    done = subprocess.CompletedProcess(("git",), returncode=128, stdout="", stderr="")

    def failing(ctx, args, cwd):
        return done

    monkeypatch.setattr(gitfs, "git", failing)
    assert auto_allow._one_index_entries(["src/rmd.rs"], str(worktree), ctx) is False
    case_root, _case_wt = make_case_project(tmp_path, "core")
    case_ctx = Ctx(
        {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(case_root)},
        {"VSDD_FACTORY_ROOT": str(case_root)},
        "gate",
        str(case_root),
    )
    assert auto_allow._one_index_entries(["lib.rs"], str(case_root), case_ctx) is False


def test_the_rule_imports_no_subprocess_of_its_own():
    """The rule starts git processes of its own never (ORCH-550): the module
    level holds no ``import subprocess`` — the reading goes through the one
    helper, hooks/gitfs.py::``git``."""
    assert not hasattr(auto_allow, "subprocess")


def test_magic_word_and_patterns_read_as_patterns(tmp_path):
    """The glob set is git's four and a leading colon is pathspec magic
    (fix-git-write-rows-C1-1): each operand here resolves to a file that
    exists on the disk, so without its check the answer would be True and
    the pattern would read as the one literal path the row approves
    (fix-git-write-rows-r2-C2-2)."""
    existing = tmp_path / "lib.rs"
    existing.write_text("fn main() {}\n", encoding="utf-8")
    for operand in ("src/?ib.rs", "src/[l]ib.rs", ":!src/lib.rs"):
        assert auto_allow._literal_path(
            "rm", operand, str(existing), []
        ) is False, operand


def _plant_dotgit_states(root, worktree):
    """The states the part-named-`.git` forms are played on (ORCH-720): a
    pointer text standing as a tracked-worktree file would, and a forged
    pointer already standing in a folder, as git's own `mv` onto the name
    leaves the disk."""
    src = worktree / "src"
    (src / "ptr.txt").write_text(
        "gitdir: %s\n" % (root / ".git" / "worktrees" / "S-1.03"),
        encoding="utf-8",
    )
    (src / "newgit").mkdir()
    (src / "newgit" / ".git").write_text(
        "gitdir: %s\n" % (root / ".git" / "worktrees" / "S-1.03"),
        encoding="utf-8",
    )
    (src / "sub" / ".git").mkdir(parents=True)
    (src / "sub" / ".git" / "x.rs").write_text("fn x() {}\n", encoding="utf-8")


def test_a_part_named_dotgit_answers_none(tmp_path, monkeypatch):
    """Every write verb answers none where an operand — as typed, as the
    reading normalizes or resolves it — or the `-C` folder holds a part
    named `.git`, compared without regard to case (ORCH-720): git carries
    such a rename out on the disk, re-pointing the worktree's own `.git`
    pointer at another worktree's git directory, so the permit rode a write
    the worktree never asked for. A name that merely begins with `.git` is
    not that part, and the read verbs are unchanged by this rule — `status`
    through a `-C` folder named `.git` answers what the worktree rule gives
    it (no decision since fix-worktree-by-place)."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _plant_dotgit_states(root, worktree)
    for command in (
        f"git -C '{worktree}' mv -f src/lib.rs .git",
        f"git -C '{worktree}' mv src/lib.rs .git",
        f"git -C '{worktree}' mv src/lib.rs src/dir/.git",
        f"git -C '{worktree}' mv src/ptr.txt src/dir/.git",
        f"git -C '{worktree}' mv src/lib.rs src/dir/.GIT",
        f"git -C '{worktree}' mv src/lib.rs src/sub/.git/config",
        f"git -C '{worktree}' mv src/lib.rs src/newgit/.git",
        f"git -C '{worktree}' add src/ptr.txt"
        f" && git -C '{worktree}' mv src/ptr.txt src/dir/.git",
        f"git -C '{worktree}' rm -q -f .git",
        f"git -C '{worktree}' restore .git",
        f"git -C '{worktree}' rm -q -f src/newgit/.git",
        f"git -C '{worktree}' restore src/sub/.git/x.rs",
        f"git -C '{worktree}' add src/sub/.git/x.rs",
        f"git -C '{worktree}' add .git",
        f"git -C '{worktree}' commit -m x -- src/sub/.git/x.rs",
        f"git -C '{worktree}/src/sub/.git' add -A",
        # the folder the call runs in, both halves of the clause: the
        # resolved folder of a leading `cd` (fix-git-write-rows-r5-C1-2 (1))
        f"cd '{worktree}/src/sub/.git' && git add -A",
        f"cd '{worktree}/src/sub/.git' && git commit -m x",
        # and the `-C` folder as typed, whose resolution cancels the part
        # (fix-git-write-rows-r5-C1-2 (2))
        f"git -C '{worktree}/src/sub/.git/..' add -A",
        f"git -C '{worktree}/src/sub/.git/..' commit -m x",
        # the pathspec's magic signature read as git reads it
        # (fix-git-write-rows-r5-C1-3)
        f"git -C '{worktree}' add ':(top).git'",
        f"git -C '{worktree}' add ':!.git'",
        f"git -C '{worktree}' add ':(icase)src/sub/.GIT/x.rs'",
        f"git -C '{worktree}' add '::.git'",
        f"git -C '{worktree}' commit -m x -- ':/:.git'",
        f"git -C '{worktree}' commit -m x -- ':!:.git'",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    # the resolved half again, the `cd` relative from the worktree
    # (fix-git-write-rows-r5-C1-2 (1))
    for command, cwd in (
        ("cd ./src/sub/.git && git add -A", worktree),
    ):
        assert _decision(root, command, '["merge-guard"]', cwd=cwd) is None, \
            command
    for command in (
        f"git -C '{worktree}' mv src/lib.rs src/new1.rs",
        f"git -C '{worktree}' mv src/lib.rs .gitignore",
        f"git -C '{worktree}' add .gitignore",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)
    # a read through a `-C` folder named `.git`: this rule leaves the read
    # verbs alone; the worktree rule that reads a folder by its place and by
    # git's two pointer files (fix-worktree-by-place, ORCH-704) gives such a
    # folder no permit, and that answer is its own
    assert _decision(
        root, f"git -C '{worktree}/src/sub/.git' status --short",
        '["merge-guard"]') is None


def test_the_launcher_withholds_the_pointer_rename_for_both_callers(
    tmp_path, monkeypatch
):
    """The real launcher with the whole registry withholds the permit for
    the rename onto the worktree's own `.git` pointer, for a plugin agent and
    for the main session (ORCH-720): the git-directory clause refuses it now
    (check 8, ORCH-1471), and the launcher's exit carries the block's code,
    while the rename to a new name keeps its permit."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _plant_dotgit_states(root, worktree)
    launch_sh, _plugin = helpers.launch_copy(tmp_path / "launch-copy")
    for caller in ("vsdd-factory:implementer", None):
        decision = _launcher_decision(
            root, launch_sh, f"git -C '{worktree}' mv -f src/ptr.txt .git",
            caller)
        assert decision == "block: write-scopes/git_directory", (caller, decision)
    kept = _launcher_decision(
        root, launch_sh, f"git -C '{worktree}' mv src/lib.rs src/new1.rs",
        "vsdd-factory:implementer")
    assert kept == "allow", kept


def test_git_carries_the_rename_onto_the_pointer_name_out(tmp_path, monkeypatch):
    """What the withheld permit stood for, played in a throwaway repository
    (ORCH-720): the rename onto `.git` the rule now leaves unanswered is,
    run by git itself, carried out on the disk with exit 0 — the worktree's
    own pointer file re-written to the other story's git directory — and one
    `add -A` and `commit` later the other story's branch has moved while the
    worktree's own has not. The hook answers no decision for the same
    rename. Every git call of the test runs inside the temporary folder."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root = tmp_path / "steal"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text(
        "".join(FACTORIES).replace("{scope}", "core"), encoding="utf-8"
    )
    _git(["git", "init", "-q", "-b", "main", "."], root)
    (root / "readme.md").write_text("seed\n", encoding="utf-8")
    _git(["git", "add", "readme.md"], root)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "seed"],
        root,
    )
    worktree = root / ".worktrees" / "S-1.02"
    other = root / ".worktrees" / "S-1.03"
    worktree.mkdir(parents=True)
    _git(["git", "worktree", "add", "-q", "-b", "story/S-1.02", str(worktree)], root)
    _git(["git", "worktree", "add", "-q", "-b", "story/S-1.03", str(other)], root)
    (other / "o.rs").write_text("fn o() {}\n", encoding="utf-8")
    _git(["git", "add", "."], other)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "other"],
        other,
    )
    (worktree / "src").mkdir()
    (worktree / "src" / "ptr.txt").write_text(
        "gitdir: %s\n" % (root / ".git" / "worktrees" / "S-1.03"),
        encoding="utf-8",
    )
    _git(["git", "add", "src/ptr.txt"], worktree)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "ptr"],
        worktree,
    )

    def heads():
        return subprocess.run(
            ["git", "rev-parse", "refs/heads/story/S-1.03",
             "refs/heads/story/S-1.02"],
            cwd=str(root), check=True, capture_output=True, text=True,
        ).stdout.split()

    before = heads()
    for caller in ("vsdd-factory:test-writer", "vsdd-factory:implementer"):
        assert _decision(root, f"git -C '{worktree}' mv -f src/ptr.txt .git",
                         '["merge-guard"]', caller=caller) is None, caller
    done = subprocess.run(
        ["git", "mv", "-f", "src/ptr.txt", ".git"],
        cwd=str(worktree), capture_output=True, text=True,
    )
    assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
    stolen = (worktree / ".git").read_text(encoding="utf-8")
    assert "worktrees/S-1.03" in stolen, stolen
    _git(["git", "add", "-A"], worktree)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "steal"],
        worktree,
    )
    after = heads()
    assert after[0] != before[0], (before, after)
    assert after[1] == before[1], (before, after)


def test_a_destination_under_a_tracked_entry_gets_no_permit(tmp_path, monkeypatch):
    """The second call of a command is judged against the disk as it stands
    before the command (ORCH-721): a `free` destination — the new name of a
    rename, absent from the disk — passes only when no parent of it answers
    as an entry of the reading, so a rename through a tracked link the
    command's own first call restored, or under a tracked file, gets no
    permit, alone and beside the restoring call. And the folder a git call
    runs in — the `-C` folder, the leading `cd`'s target among them — must
    stand on the disk as a real directory when the call is judged, the
    base's one narrowed cell: a `-C` folder absent from the disk answers no
    decision where it answered allow (git fails there today). A parent that
    is a folder of the index is no such entry: the rename into `src/gone`
    after its restore keeps its allow."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    (worktree / "link-out").symlink_to(str(root))
    _git(["git", "add", "link-out"], worktree)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "link"],
        worktree,
    )
    (worktree / "link-out").unlink()  # tracked, absent from the disk
    for command in (
        f"git -C '{worktree}' restore link-out"
        f" && git -C '{worktree}' mv src/lib.rs link-out/new.rs",
        f"git -C '{worktree}' mv src/lib.rs link-out/new.rs",
        f"git -C '{worktree}' restore link-out"
        f" && git -C '{worktree}/link-out' mv src/lib.rs m2.rs",
        f"git -C '{worktree}' restore link-out"
        f" && git -C '{worktree}/link-out' add -A",
        f"git -C '{worktree}' restore link-out"
        f" && git -C '{worktree}/link-out' commit -m x",
        f"git -C '{worktree}/link-out' add -A",
        f"git -C '{worktree}/link-out' commit -m x",
        f"git -C '{worktree}/nosuchdir' add -A",
        f"cd '{worktree}/nosuchdir' && git add -A",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    # the leading `cd`'s folder owes the same presence on the disk
    # (fix-git-write-rows-r5-C1-2 (4)), from the worktree and spelled from
    # the root — the read `status` among them, the clause is every row's
    for command, cwd in (
        ("cd ./src/nosuch && git add -A", worktree),
        ("cd ./nosuch && git status --short", worktree),
        ("cd ./link-out && git add -A", worktree),
        ("cd ./.worktrees/S-1.02/src/nosuch && git add -A", root),
        ("cd ./.worktrees/S-1.02/nosuch && git status --short", root),
        ("cd ./.worktrees/S-1.02/link-out && git add -A", root),
    ):
        assert _decision(root, command, '["merge-guard"]', cwd=cwd) is None, \
            command
    # the allow control: a leading `cd` into a folder that stands
    control = _decision(root, "cd ./src && git add -A", '["merge-guard"]',
                        cwd=worktree)
    assert control is not None and control[0] == "allow", control
    for command in (
        f"git -C '{worktree}' restore src/gone/g.rs"
        f" && git -C '{worktree}' mv src/lib.rs src/gone/zz.rs",
        f"git -C '{worktree}' mv src/lib.rs src/new1.rs",
        f"git -C '{worktree}/src' add -A",
    ):
        decision = _decision(root, command, '["merge-guard"]')
        assert decision is not None and decision[0] == "allow", (command, decision)


def test_the_booking_parity_holds(tmp_path, monkeypatch):
    """The booking's parity with the judging is held by the reading
    (fix-git-write-rows-r4-C2-2): a name the booking missed while the
    reading stands answers none — fail closed — never a pass against an
    answer the reading was not asked for. Two renames in one command ride
    the one reading (the second onto a name the index holds: none), a
    staged restore beside an `rm` is judged on the booked names, and the
    counting shows ONE git process for the command."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    (worktree / "link-dang").unlink()  # tracked, absent: `rm --cached` reads it held
    # a staged file src/y where HEAD holds the folder src/y and the disk the
    # folder with an untracked a.rs
    _git(["git", "rm", "-r", "-q", "--cached", "src/y"], worktree)
    shutil.rmtree(worktree / "src" / "y")
    (worktree / "src" / "y").write_text("a file\n", encoding="utf-8")
    _git(["git", "add", "src/y"], worktree)
    (worktree / "src" / "y").unlink()
    (worktree / "src" / "y").mkdir()
    (worktree / "src" / "y" / "a.rs").write_text("untracked\n", encoding="utf-8")
    for command in (
        f"git -C '{worktree}' mv src/lib.rs src/new1.rs"
        f" && git -C '{worktree}' mv src/dir/a.rs src/del.rs",
        f"git -C '{worktree}' rm --cached link-dang"
        f" && git -C '{worktree}' restore --staged src/y/a.rs",
        f"git -C '{worktree}' rm --cached link-dang"
        f" && git -C '{worktree}' mv src/lib.rs src/gone",
        # the booking asks the reading nothing for a call the rule refuses
        # on a part named `.git` (ORCH-720): the restore rides the reading,
        # the rename's `.git` name never enters it
        f"git -C '{worktree}' restore --staged src/del.rs"
        f" && git -C '{worktree}' mv src/lib.rs src/dir/.git",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    from vsdd.hooks import gitfs

    calls: list = []
    real = gitfs.git

    def counted(ctx, args, cwd):
        calls.append(tuple(str(word) for word in args))
        return real(ctx, args, cwd)

    monkeypatch.setattr(gitfs, "git", counted)
    allowed = _decision(
        root,
        f"git -C '{worktree}' rm --cached link-dang"
        f" && git -C '{worktree}' restore --staged src/lib.rs",
        '["merge-guard"]',
    )
    assert allowed is not None and allowed[0] == "allow", allowed
    assert len(calls) == 1, calls
    # fail closed: a booking that misses a name the judging then asks —
    # here the staged restore's — is refused, never judged on stale answers
    monkeypatch.setattr(auto_allow, "_book_literal_calls", lambda ctx, bookings: None)
    for command in (
        f"git -C '{worktree}' rm --cached link-dang"
        f" && git -C '{worktree}' restore --staged src/y/a.rs",
        f"git -C '{worktree}' rm --cached link-dang"
        f" && git -C '{worktree}' restore --staged src/lib.rs",
    ):
        assert _decision(root, command, '["merge-guard"]') is None, command
    solo = _decision(root, f"git -C '{worktree}' restore --staged src/lib.rs",
                     '["merge-guard"]')
    assert solo is not None and solo[0] == "allow", solo


def test_the_reading_is_never_asked_for_a_dotgit_name(tmp_path, monkeypatch):
    """The booking asks the reading nothing for a call whose folder holds a
    part named `.git` (ORCH-720): one command, one `ls-files`, and no
    pathspec of it names `.git` — the command's budget is spent on the
    names that matter, never on a name the rule refuses."""
    _install_standin(monkeypatch, tmp_path / "standin-plugin")
    root, worktree = _git_story_project(tmp_path)
    _plant_dotgit_states(root, worktree)
    from vsdd.hooks import gitfs

    seen: list = []
    real = gitfs.git

    def counted(ctx, args, cwd):
        seen.append(tuple(str(word) for word in args))
        return real(ctx, args, cwd)

    monkeypatch.setattr(gitfs, "git", counted)
    decision = _decision(
        root,
        f"git -C '{worktree}' rm -q -f src/del.rs"
        f" && git -C '{worktree}' mv src/lib.rs src/dir/.git",
        '["merge-guard"]',
    )
    assert decision is None, decision
    assert len(seen) == 1, seen
    assert "src/del.rs" in seen[0], seen
    assert not any(auto_allow._holds_dotgit(word) for word in seen[0]), seen
    # the same for a call whose `-C` folder holds the part
    # (fix-git-write-rows-r5-C1-1): the reading is asked for the restore's
    # name alone, never for the refused rm's
    seen.clear()
    decision = _decision(
        root,
        f"git -C '{worktree}' restore --staged src/rmd.rs"
        f" && git -C '{worktree}/src/sub/.git' rm -q -f ../../del.rs",
        '["merge-guard"]',
    )
    assert decision is None, decision
    assert len(seen) == 1, seen
    assert "src/rmd.rs" in seen[0], seen
    assert "src/del.rs" not in seen[0], seen


def _launcher_decision(root, launch_sh, command: str, caller):
    """One Bash call through the tree's real launcher with the whole
    registry; the permission decision string, or ``None`` when the hook
    answers nothing."""
    from tests.hooks._helpers import INTERPRETERS

    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": command}
    if caller:
        payload["agent_type"] = caller
        payload["agent_id"] = "fgw-launch-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    done = helpers.launch(
        INTERPRETERS["sh"], launch_sh, ["hook", "gate"], root,
        stdin_text=json.dumps(payload),
        env={
            "VSDD_FACTORY_ROOT": str(root),
            "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
            "HOME": str(Path(root).parent),
            "LC_ALL": "C",
        },
    )
    if done.returncode != 0:
        # A block: the launcher exits 2 with the rule's tag line on stderr
        # (the git-directory clause refuses a rename onto the worktree's own
        # `.git` entry now, ORCH-1471); the decision names the code.
        found = re.search(r"\[([a-z-]+/[a-z_]+) b-[0-9a-f]+\]", done.stderr)
        assert found, done.stderr
        return f"block: {found.group(1)}"
    if not done.stdout.strip():
        return None
    spec = json.loads(done.stdout).get("hookSpecificOutput", {})
    return spec.get("permissionDecision")


def _git_story_project(tmp_path):
    """A factory project whose story worktree is a real linked git worktree
    of a real repository: the project root is the main checkout, the worktree
    carries ``story/S-1.02``, and it holds a committed ``src/lib.rs``, the
    committed ``src/gone/g.rs`` with a staged change under ``src/gone`` whose
    folder is then removed from the disk (a folder of two entries that lives
    only in the index), the committed ``src/one/only.rs`` with a staged
    change and its folder likewise removed (a folder of one entry),
    ``src/rmd.rs``, ``src/old.rs`` and ``src/del.rs`` (the last unlinked
    after the commit, its entry left to the index), the committed
    ``src/y/a.rs``, ``src/y/b.rs`` and ``src/x/a.rs`` for the states the
    folder tests build from them, a committed submodule pointer ``src/sub``
    (a gitlink whose folder never stands on the disk, with a staged change of
    its commit, fix-git-write-rows-r3-C1-1), the committed names of a
    dangling symbolic link ``link-dang`` and of a symbolic link to the
    tracked folder ``src/dir`` (``link-dir``, whose ``d.rs`` is unlinked
    after the commit, fix-git-write-rows-r3-C1-2), and the committed
    ``src/bad/x\\xff.rs`` — a name that is no UTF-8, carried into the index
    in bytes after ``git add .`` so that it never stands on the disk, a
    file system refusing to create it (fix-git-write-rows-r2-C2-2), and
    the committed folder ``top``
    with a staged change of ``a.rs`` and an unstaged one of ``b.rs`` beside
    the committed file ``src/top``, the paths the spellings through
    ``link-dir`` and out with ``..`` read by their text and by their realpath
    (fix-git-write-rows-r3-C2-1). The submodule pointer enters the index
    after ``git add .`` and is committed in ``HEAD`` with mode 160000
    (fix-git-write-rows-r3-C2-3). The name that is no UTF-8 enters the
    index in bytes, through ``hash-object`` and ``update-index
    --index-info`` on standard input, and never stands on the disk: a
    file system may refuse to create it, and an index call refused off
    macOS is this machine's broken fixture and raises."""
    root = tmp_path / "git-project"
    (root / ".factory").mkdir(parents=True)
    (root / ".factory" / "factory.toml").write_text(
        "".join(FACTORIES).replace("{scope}", "core"), encoding="utf-8"
    )
    _git(["git", "init", "-q", "-b", "main", "."], root)
    (root / "readme.md").write_text("seed\n", encoding="utf-8")
    _git(["git", "add", "readme.md"], root)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "seed"],
        root,
    )
    worktree = root / ".worktrees" / "S-1.02"
    worktree.mkdir(parents=True)
    _git(
        ["git", "worktree", "add", "-q", "-b", "story/S-1.02", str(worktree)],
        root,
    )
    src = worktree / "src"
    for name in ("lib.rs", "rmd.rs", "old.rs", "del.rs", "gone/g.rs",
                 "one/only.rs", "y/a.rs", "y/b.rs", "x/a.rs", "dir/a.rs",
                 "dir/d.rs"):
        path = src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fn f() {}\n", encoding="utf-8")
    # the names of the two symbolic links the symlink tests read: the links
    # are tracked files of the index, git's mode 120000, and git never walks
    # through them to add what they point at
    (worktree / "link-dang").symlink_to("src/nothere.rs")
    (worktree / "link-dir").symlink_to("src/dir")
    # the folder the spellings through the link and out with `..` name, beside
    # the file whose path their realpath would walk to
    # (fix-git-write-rows-r3-C2-1)
    (worktree / "top").mkdir()
    (worktree / "top" / "a.rs").write_text("fn a() {}\n", encoding="utf-8")
    (worktree / "top" / "b.rs").write_text("fn b() {}\n", encoding="utf-8")
    (src / "top").write_text("fn t() {}\n", encoding="utf-8")
    # the two quoted names the reading takes in bytes: committed, then gone
    # from the disk (fix-git-write-rows-r4-C1-4)
    (src / "dé.rs").write_text("fn d() {}\n", encoding="utf-8")
    (src / 'q"t.rs').write_text("fn q() {}\n", encoding="utf-8")
    _git(["git", "add", "."], worktree)
    # a name that is no UTF-8, held by the index in bytes and never on the
    # disk: a file system may refuse to create such a name (macOS answers
    # with Errno 92, Illegal byte sequence), so it enters git through the
    # index alone — hash-object, then update-index --index-info with the
    # one line on standard input, no argument of a process carrying the
    # name — and the folder src/bad never stands on the disk
    blobbed = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=str(worktree),
        input=b"fn b() {}\n",
        check=True,
        capture_output=True,
    ).stdout
    index_line = b"100644 " + blobbed.strip() + b"\tsrc/bad/x\xff.rs\x00"
    carried = subprocess.run(
        ["git", "update-index", "-z", "--index-info"],
        cwd=str(worktree),
        input=index_line,
        capture_output=True,
        check=False,
    )
    if carried.returncode != 0 and sys.platform != "darwin":
        # off macOS a refusal is a broken fixture on this machine, not the
        # runner's fact: it raises with git's stderr, and no test skips for
        # it (the round's C1-2)
        raise RuntimeError(
            "git update-index --index-info refused the fixture's name"
            " (the way out is macOS's alone): "
            + carried.stderr.decode("utf-8", "replace")
        )
    # the way out, on macOS alone: a git that refuses the name leaves that
    # one entry out of the index and the fixture goes on as `git add .`
    # left it; the tests that read src/bad ask the index
    # (_bad_entry_is_staged, `git ls-files -z -- src/bad`) and skip there
    # a submodule pointer committed as a gitlink, its folder never on the
    # disk: the pointer enters after `git add .`, which drops the entry of a
    # path nothing stands behind (fix-git-write-rows-r3-C2-3)
    _git(["git", "update-index", "--add", "--cacheinfo",
          "160000,1111111111111111111111111111111111111111,src/sub"], worktree)
    _git(
        ["git", "-c", "user.email=t@t", "-c", "user.name=T", "commit", "-qm", "work"],
        worktree,
    )
    listed = subprocess.run(
        ["git", "ls-tree", "HEAD", "src/sub"],
        cwd=str(worktree), check=True, capture_output=True, text=True,
    ).stdout
    assert listed.startswith("160000 "), listed
    # the staged change of the submodule's pointer, after the commit
    _git(["git", "update-index", "--add", "--cacheinfo",
          "160000,2222222222222222222222222222222222222222,src/sub"], worktree)
    # the staged and the unstaged change of the folder top/
    (worktree / "top" / "a.rs").write_text("fn a2() {}\n", encoding="utf-8")
    _git(["git", "add", "top/a.rs"], worktree)
    (worktree / "top" / "b.rs").write_text("fn b2() {}\n", encoding="utf-8")
    # the staged changes the folder would lose, then the disks without them
    (src / "gone" / "g.rs").write_text("pub gone2;\n", encoding="utf-8")
    (src / "gone" / "h.rs").write_text("pub new;\n", encoding="utf-8")
    (src / "one" / "only.rs").write_text("pub one2;\n", encoding="utf-8")
    (src / "x" / "a.rs").write_text("pub x2;\n", encoding="utf-8")
    _git(["git", "add", "src/gone", "src/one", "src/x"], worktree)
    shutil.rmtree(src / "gone")
    shutil.rmtree(src / "one")
    shutil.rmtree(src / "x")
    (src / "x").write_text("untracked file\n", encoding="utf-8")
    # files deleted from the disk whose entries the index still holds
    (src / "del.rs").unlink()
    (src / "dir" / "d.rs").unlink()
    (src / "dé.rs").unlink()
    (src / 'q"t.rs').unlink()
    # the untracked links the -C folder spellings climb through: the link is
    # followed by git's chdir before the `..` after it climbs out of its
    # target (fix-git-write-rows-r4-C1-1)
    (src / "up").symlink_to("../top")
    (src / "up-rel").symlink_to("../top")
    return root, worktree


def _git(args, cwd):
    subprocess.run(args, cwd=str(cwd), check=True, capture_output=True)


def _bad_entry_is_staged(worktree):
    """Whether the fixture's one entry of ``src/bad`` — the name that is no
    UTF-8 — stands in the worktree's index: a git that refused the name
    left it out, and the tests that read src/bad skip on this answer."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--", "src/bad"],
        cwd=str(worktree),
        check=True,
        capture_output=True,
    ).stdout
    return bool(listed)


def _decision(root, command: str, judging: str, caller: str = CALLER,
              cwd=None):
    """One Bash call of the caller through the real hook runner; the
    decision tuple, or ``None`` when the runner answers nothing. ``cwd`` is
    the folder the call is made from — the project root unless a relative
    `cd` form is played from the worktree."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "fgw-1",
        "cwd": str(root if cwd is None else cwd),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "fgw-tie-1",
        "tool_input": {"command": command},
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
        "HOME": str(Path(root).parent),
        "AA_JUDGING": judging,
        "AA_JUDGE": "{}",
    }
    code, out, err = helpers.run_hook(payload, "gate", entries=[ROW], env=env)
    assert code == 0, (out, err)
    if not out.strip():
        return None
    parsed = json.loads(out)
    specific = parsed.get("hookSpecificOutput", {})
    return specific.get("permissionDecision"), specific.get("permissionDecisionReason", "")
