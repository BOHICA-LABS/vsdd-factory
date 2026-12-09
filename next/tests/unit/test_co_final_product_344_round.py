"""ORCH-1732 (round co-final-product-344): a tracked file whose name holds a
carriage return is listed under the name git tracks, not with a line feed in
its place, and the gate then names the file a person can find.

Measured on the base a5bc8c05 (2026-12-08): with ``src/Icon<cr>`` tracked
under the glob ``src/**``, the checkout's listing and the library's listing
answer ``src/Icon<lf>``, and ``Gate.static`` answers ``F-REGISTERED: cannot
measure: src/Icon<lf> cannot be read`` and the same for ``F-INTERFACE``; the
commit's listing (a bytes read) names the file as git tracks it. The world
plants all three shapes the round's rider names: a carriage return alone
inside the name, one directly before a line feed, and one as the name's last
character. A file system that refuses such a name skips the world by that
reason.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.unit import flags_story_project as world
from tests.unit._repo import set_keys
from vsdd.state import gitrun

BODY = "from flagwire import OVERRIDES\n\ndirect = OVERRIDES[checkout_v2]\n"

#: The bypass the gate must keep naming beside the carriage-return names.
RUN_PY = "src/run.py"

#: The three shapes of a name that holds a carriage return, plus the bypass.
CR_NAMES = [
    "src/Ic\ron.txt",     # a carriage return alone inside the name
    "src/re\r\nad.txt",   # a carriage return directly before a line feed
    "src/Icon\r",         # a carriage return as the name's last character
    RUN_PY,
]


def _git(tree, *args):
    done = subprocess.run(["git", *args], cwd=str(tree), capture_output=True)
    assert done.returncode == 0, (args, done.stderr)
    return done.stdout.decode("utf-8", "surrogateescape")


def _commit(tree, message):
    """A commit that needs no machine-wide identity."""
    _git(tree, "-c", "user.name=Round 344", "-c",
         "user.email=round344@example.invalid", "commit", "-qm", message)


def _empty_repo(root):
    """A scratch repository with no history in it: the tree it lives in."""
    tree = root / "repo"
    tree.mkdir()
    _git(root, "init", "-q", "repo")
    return tree


def _plant_cr_world(tmp_path):
    """The flags story world with carriage-return names tracked under
    ``src/**``; ``(root, tree)``. Skips when the file system refuses a
    name (said in the skip reason), as a file system that is not Linux
    may."""
    root, _run = world.make_project(tmp_path)
    set_keys(root, "paths", source=["src/**"])
    world._flush(root)
    tree = world.worktree_of(root)
    for name in CR_NAMES:
        try:
            (tree / name).parent.mkdir(parents=True, exist_ok=True)
            (tree / name).write_text(BODY, encoding="utf-8")
        except (OSError, ValueError) as exc:
            pytest.skip(f"the file system refuses the name: {exc}")
    _git(tree, "add", "--", *CR_NAMES)
    _commit(tree, "carriage return names")
    return root, tree


@pytest.fixture(scope="module")
def cr_world(tmp_path_factory):
    root, tree = _plant_cr_world(tmp_path_factory.mktemp("cr-names"))
    yield root, tree


def _config_of(root):
    from vsdd.config import load
    return load(Path(root) / ".factory" / "factory.toml")


def _spec_of(root, tree, config):
    head = _git(tree, "rev-parse", "HEAD").strip()
    base = _git(tree, "rev-parse", "HEAD~1").strip()
    return head, base, {"story": world.STORY, "head": head, "base": base,
                        "cycle": "c-1", "worktree": tree, "config": config}


def test_the_checkouts_listing_names_the_tracked_whole(cr_world):
    """The checkout's listing and the library's listing name the file as
    git tracks it: each equals the commit's listing (a bytes read), which
    the base never answered (measured on a5bc8c05, 2026-12-08)."""
    from vsdd.flags import story_checks as SCK
    from vsdd.gates.gatelib import tracked_of_class

    root, tree = cr_world
    config = _config_of(root)
    head = _git(tree, "rev-parse", "HEAD").strip()
    checkout = SCK._files_of_class(tree, config, "source", "")
    at_commit = SCK._files_of_class(tree, config, "source", head)
    library = tracked_of_class(tree, config, "source")
    for name in CR_NAMES:
        assert name in checkout, f"the checkout's listing lost {name!r}"
        assert name in at_commit, f"the commit's listing lost {name!r}"
        assert name in library, f"the library's listing lost {name!r}"
    assert checkout == at_commit, "the checkout's listing is not the commit's"


def test_a_z_listing_through_the_text_reader_is_the_bytes_listing(cr_world):
    """The reader's own cell: ``ls-files -z`` through :func:`gitrun.git`
    answers what ``gitrun.git_bytes`` answers, byte for byte."""
    root, tree = cr_world
    through_text = [one for one in gitrun.git(tree, "ls-files", "-z").split("\0") if one]
    through_bytes = [
        one for one in
        gitrun.git_bytes(tree, "ls-files", "-z").decode("utf-8", "surrogateescape").split("\0")
        if one]
    assert through_text == through_bytes
    for name in CR_NAMES:
        assert name in through_text, f"the -z listing lost {name!r}"


def test_diff_z_names_the_added_whole(cr_world):
    """``diff --name-only -z`` (gatelib.frozen_set's read) names the name
    git tracks."""
    root, tree = cr_world
    head = _git(tree, "rev-parse", "HEAD").strip()
    base = _git(tree, "rev-parse", "HEAD~1").strip()
    added = [one for one in
             gitrun.git(tree, "diff", "--name-only", "-z", "--no-renames",
                        base, head).split("\0") if one]
    assert sorted(CR_NAMES) == sorted(added)


def test_ls_tree_z_names_the_whole(cr_world):
    """``ls-tree -z --name-only`` of a carriage-return name answers the
    name (dependencies._at_revision's read)."""
    root, tree = cr_world
    head = _git(tree, "rev-parse", "HEAD").strip()
    listed = [one for one in
              gitrun.git(tree, "ls-tree", "-z", "--name-only", head, "--",
                         "src/Icon\r").split("\0") if one]
    assert listed == ["src/Icon\r"]


def test_gate_static_is_not_stopped_and_still_names_the_bypass(cr_world):
    """Gate.static answers the bypass in ``src/run.py`` and no longer a
    cannot-measure of a file that does not exist: nothing is quieter."""
    from vsdd.flags import story_checks as SCK

    root, tree = cr_world
    config = _config_of(root)
    _, _, spec = _spec_of(root, tree, config)
    rows = SCK.Gate(root, spec, since="", suite=None, command=None,
                    base_cases=None, base_tree=None).static()
    stopped = [row for row in rows if "cannot be read" in row]
    assert stopped == [], f"the gate still stops: {stopped}"
    assert "F-INTERFACE: src/run.py:3 reaches around the interface" in rows


def test_log_z_keeps_a_carriage_return_in_a_field(tmp_path_factory):
    """A field of a NUL-separated log holds the carriage return git wrote
    (delivery/branch.py's read of the author line). The test plants a
    world of its own, so the round's only commit into ``cr_world`` is
    gone: no test of the world writes into it, and its readers answer
    rightly in any order."""
    root, tree = _plant_cr_world(tmp_path_factory.mktemp("log-cr"))
    (tree / "src" / "later.py").write_text(BODY, encoding="utf-8")
    _git(tree, "add", "src/later.py")
    _git(tree, "-c", "user.name=A\rB", "-c", "user.email=cr@example.invalid",
         "commit", "-qm", "author with a carriage return")
    fields = gitrun.git(tree, "log", "-z", "--no-walk", "--format=%H%x1f%an <%ae>",
                        "HEAD").split("\0")
    assert fields[0].split("\x1f")[1] == "A\rB <cr@example.invalid>"


def test_a_stream_without_z_keeps_the_text_rule_it_had(tmp_path_factory):
    """The forbidden direction, cell for cell: where no name holds a
    carriage return, a non-NUL stream answers exactly what it always
    answered — every ``\\r\\n`` and every lone ``\\r`` a ``\\n`` (measured
    on the base a5bc8c05, 2026-12-08)."""
    root, tree = _plant_cr_world(tmp_path_factory.mktemp("crlf-world"))
    (tree / "src" / "crlf.txt").write_text(
        "line one\r\nline two\r\nline three\r", encoding="utf-8")
    _git(tree, "add", "src/crlf.txt")
    _commit(tree, "crlf body\r\n\r\nsecond line\r\n")
    assert gitrun.git(tree, "show", "HEAD:src/crlf.txt") == \
        "line one\nline two\nline three"
    assert gitrun.git(tree, "log", "--format=%B", "-n", "1", "HEAD") == \
        "crlf body\n\nsecond line\n"
    quoted = gitrun.git(tree, "ls-files", "--", "src")
    assert '"src/Icon\\r"' in quoted  # a non-z listing C-quotes the name


def test_a_text_input_still_reaches_git(tmp_path_factory):
    """``input`` given as text (gates/delivered.py's batch-check) is fed
    as the bytes of its UTF-8 encoding."""
    root, tree = _plant_cr_world(tmp_path_factory.mktemp("input-world"))
    head = _git(tree, "rev-parse", "HEAD").strip()
    answer = gitrun.git(tree, "cat-file", "--batch-check", input=head + "\n")
    assert answer.startswith(head + " commit ")


def test_a_refusing_hook_stderr_keeps_the_text_rule(tmp_path_factory):
    """Git's own message on a refused commit keeps the text rule it always
    had: a pre-commit hook whose stderr is ``'hook refuses\\r\\nsecond
    line\\r\\nprogress 50%\\rdone\\n'`` is carried by ``GitError.stderr``
    folded, every ``\\r\\n`` and every lone ``\\r`` a ``\\n`` — the fold's
    own cell, a stream without ``-z`` (finding co-final-product-344-C1-1;
    the lone carriage return inside ``progress 50%\\rdone`` is finding
    co-final-product-344-C2-1; measured on the cure, 2026-12-08)."""
    tree = _empty_repo(tmp_path_factory.mktemp("hook-world"))
    (tree / "a.txt").write_text("x\n", encoding="utf-8")
    _git(tree, "add", "a.txt")
    _commit(tree, "base")
    hook = tree / ".git" / "hooks" / "pre-commit"
    hook.write_text(
        "#!/bin/sh\nprintf 'hook refuses\\r\\nsecond line\\r\\nprogress"
        " 50%%\\rdone\\n' >&2\nexit 1\n",
        encoding="utf-8")
    hook.chmod(0o755)
    (tree / "b.txt").write_text("y\n", encoding="utf-8")
    _git(tree, "add", "b.txt")
    with pytest.raises(gitrun.GitError) as raised:
        gitrun.git(tree, "-c", "user.name=Round 344", "-c",
                   "user.email=round344@example.invalid", "commit", "-qm",
                   "second")
    assert raised.value.stderr == "hook refuses\nsecond line\nprogress 50%\ndone\n"
    assert "\r" not in str(raised.value)


def test_a_text_input_of_lone_bytes_still_reaches_git(tmp_path_factory):
    """``input`` given as text is encoded UTF-8 with surrogateescape, so
    the lone bytes a diff can carry (gate_evidence feeds ``patch-id`` a
    diff read this way) reach git as they were read: the text call and the
    bytes call answer one object id (finding co-final-product-344-C1-1)."""
    tree = _empty_repo(tmp_path_factory.mktemp("lonely-bytes"))
    raw = b"\xff\xfe\n"
    from_text = gitrun.git(tree, "hash-object", "--stdin",
                           input=raw.decode("utf-8", "surrogateescape"))
    from_bytes = gitrun.git_bytes(tree, "hash-object", "--stdin", input=raw)
    assert from_text == from_bytes.decode("ascii").rstrip("\n")


def test_log_range_lists_a_subject_holding_an_inner_carriage_return(tmp_path_factory):
    """A verbatim commit whose subject holds an inner carriage return is
    listed by ``handcommits._log_range`` with that subject, as git wrote
    it: the base answered the 5.4 shape refusal, the fold having made a
    fourth field — the one caller's answer the cure moved (finding
    co-final-product-344-C1-2). Held by the row
    ``orch1732-cr-whole-names``, whose break turns this test red."""
    from vsdd.state import handcommits

    tree = _empty_repo(tmp_path_factory.mktemp("log-range-cr"))
    (tree / "f.txt").write_text("x\n", encoding="utf-8")
    _git(tree, "add", "f.txt")
    _commit(tree, "base")
    (tree / "g.txt").write_text("y\n", encoding="utf-8")
    _git(tree, "add", "g.txt")
    gitrun.git(tree, "-c", "user.name=Round 344", "-c",
               "user.email=round344@example.invalid", "commit", "-qm",
               "inner\rcr subject\n\nStory: S-2\n", "--cleanup=verbatim")
    head = _git(tree, "rev-parse", "HEAD").strip()
    start = _git(tree, "rev-parse", "HEAD~1").strip()
    rows = handcommits._log_range(tree, start, head)
    assert [row["subject"] for row in rows] == ["inner\rcr subject"]


@pytest.fixture(scope="module")
def reader_cells(tmp_path_factory):
    """A small repository whose streams hold the cells ORCH-1823 names, one
    apiece: CRLF content readable under a branch whose name merely holds
    ``-z``, a blob with a lone carriage return inside a line, a blob that
    begins with a byte order mark, and a CRLF commit message."""
    tree = _empty_repo(tmp_path_factory.mktemp("reader-cells"))
    (tree / "crlf.txt").write_text(
        "line one\r\nline two\r\nline three\r\n", encoding="utf-8")
    (tree / "inner.txt").write_bytes(b"alpha\rbeta\n")
    (tree / "bom.txt").write_bytes(b"\xef\xbb\xbfbom body\n")
    _git(tree, "add", "--", "crlf.txt", "inner.txt", "bom.txt")
    _git(tree, "-c", "user.name=Round 344", "-c",
         "user.email=round344@example.invalid", "commit", "-qm",
         "crlf body\r\n\r\nsecond line\r\n", "--cleanup=verbatim")
    _git(tree, "branch", "fix-z")
    return tree, _git(tree, "rev-parse", "HEAD").strip()


def test_a_word_that_only_holds_z_leaves_the_fold_on(reader_cells):
    """A word that merely holds ``-z`` (the branch ``fix-z``) is no option:
    the stream of lines answers folded as every stream without ``-z`` does
    (finding ORCH-1823, case 1; measured on 5e7c3563, 2026-12-08)."""
    tree, _ = reader_cells
    assert gitrun.git(tree, "show", "fix-z:crlf.txt") == \
        "line one\nline two\nline three"


def test_bytes_that_are_no_utf8_come_back_by_surrogateescape(tmp_path_factory):
    """Bytes that are no UTF-8 — in a blob, in a tracked name (carried
    into the index by ``update-index --cacheinfo``, in bytes) and in a
    refused hook's message — come back by surrogateescape: each answer
    encodes back to the bytes git wrote (finding ORCH-1823, case 2;
    measured on 5e7c3563, 2026-12-08)."""
    tree = _empty_repo(tmp_path_factory.mktemp("non-utf8"))
    raw = "caf\xe9 cr\xe9me".encode("latin-1")
    oid = gitrun.git_bytes(tree, "hash-object", "-w", "--stdin",
                           input=raw).decode("ascii").strip()
    content = gitrun.git(tree, "cat-file", "-p", oid)
    assert content.encode("utf-8", "surrogateescape") == raw
    name_b = b"na\xefve.txt"
    _git(tree, "update-index", "--add", "--cacheinfo",
         f"100644,{oid},{os.fsdecode(name_b)}")
    listing = gitrun.git(tree, "-c", "core.quotePath=false", "ls-files",
                         "--", os.fsdecode(name_b))
    assert listing.encode("utf-8", "surrogateescape") == name_b
    hook = tree / ".git" / "hooks" / "pre-commit"
    hook.write_bytes(b"#!/bin/sh\nprintf 'refuses caf\xe9\\n' >&2\nexit 1\n")
    hook.chmod(0o755)
    (tree / "z.txt").write_text("z\n", encoding="utf-8")
    _git(tree, "add", "z.txt")
    with pytest.raises(gitrun.GitError) as raised:
        gitrun.git(tree, "commit", "-qm", "hook case")
    assert raised.value.stderr.encode("utf-8", "surrogateescape") == b"refuses caf\xe9\n"


def test_a_byte_order_mark_at_a_streams_start_is_kept(reader_cells):
    """The decoder keeps the byte order mark git wrote at the stream's
    start (finding ORCH-1823, case 3; measured on 5e7c3563, 2026-12-08)."""
    tree, _ = reader_cells
    assert gitrun.git(tree, "cat-file", "-p", "HEAD:bom.txt") == "\ufeffbom body"


def test_a_lone_carriage_return_inside_a_line_answers_a_line_feed(reader_cells):
    """A lone carriage return inside a content line answers a line feed in
    its place — inside the line, not at the stream's end, where the
    reader's trim would hide it (finding ORCH-1823, case 4; measured on
    5e7c3563, 2026-12-08)."""
    tree, _ = reader_cells
    assert gitrun.git(tree, "cat-file", "-p", "HEAD:inner.txt") == "alpha\nbeta"


def test_a_stream_with_a_nul_from_its_format_is_still_folded(reader_cells):
    """A NUL a format writes (``%x00``) makes no NUL-separated stream: a
    stream that holds one, with no ``-z`` among the words, is folded all
    the same (finding ORCH-1823, case 5; measured on 5e7c3563,
    2026-12-08). The commit is verbatim, so the stored message really
    holds the carriage returns git's cleanup would strip."""
    tree, _ = reader_cells
    assert gitrun.git(tree, "log", "--format=%x00%B", "-n", "1", "HEAD") == \
        "\x00crlf body\n\nsecond line\n"


def test_a_z_behind_the_path_marker_turns_the_fold_off(reader_cells):
    """A path word ``-z`` behind the path marker ``--`` turns the fold off:
    the answer of the day, pinned by the ruling on the report of
    co-final-product-344 (Q3, way (a), left as built) — ``git grep -n
    <pattern> <head> -- crlf.txt -z`` answers the line with its carriage
    return (finding ORCH-1823, case 6; measured on 5e7c3563, 2026-12-08)."""
    tree, head = reader_cells
    answer = gitrun.git(tree, "grep", "-n", "line one", head, "--",
                        "crlf.txt", "-z")
    assert answer.endswith(":line one\r")
