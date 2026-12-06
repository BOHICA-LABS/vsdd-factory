"""The close-out rounds co-final-product-47-1 and -2, and the further pass
-r2 (C2-1): the patch writer holds git's bytes where the base could write no
file, and the base's file everywhere else (WB-flags-core-7). The writer
(``gates/diffpatch.py::write_patch``) read the diff as text and re-encoded
it, so on a story whose diff holds bytes that are not UTF-8 (a Latin-1
legacy source, a cp1252 fixture) every green gate died with
``UnicodeEncodeError`` — measured on the round's base: ``'utf-8' codec
can't encode character '\\udce9' in position 127: surrogates not allowed``.
It reads ``gitrun.git_bytes`` now: a diff that decodes as UTF-8 is written
exactly as the base's writer wrote it — the text reader's own rule on the
decoded text (every ``\\r\\n`` and every lone ``\\r`` a ``\\n``, one final
newline off), encoded as UTF-8, ``gitrun.git(...).encode("utf-8")`` — and a
diff that does not decode is kept as git's bytes with one final newline off;
through the green gate's own call and review prepare's alike. The name, the
place and the atomic rename stand as the landed tests' worlds held them."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.unit import gate_project
from tests.unit.gate_project import STORY, run_gate
from tests.unit.test_gate_green import green_ready
from tests.unit.test_verdicts_rest_review import _commit, _ready, _vsdd
from vsdd.gates.diffpatch import write_patch
from vsdd.state import gitrun

# The Latin-1 line the worlds below put in a story's diff: "café crème" as
# code page 850-era bytes, no UTF-8 anywhere in it.
LATIN1_LINE = b"caf\xe9 cr\xe8me"

_DIFF = ("diff", "--no-color", "--no-ext-diff")


def _git_bytes_less_one_newline(tree, base: str, head: str) -> bytes:
    """Git's bytes under ``gitrun.git``'s trailing-newline rule — one final
    newline off: the file for a diff that is not UTF-8; the base's file only
    for a UTF-8 diff that holds no CR."""
    raw = gitrun.git_bytes(tree, *_DIFF, base, head)
    return raw[:-1] if raw.endswith(b"\n") else raw


def _latin_notes(tree: Path) -> None:
    """A legacy file whose bytes are not UTF-8, added to the story's tree."""
    path = tree / "legacy" / "notes.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"Ancienne note: " + LATIN1_LINE + b"\n")


def _git_out(tree: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(tree), *args], check=True, capture_output=True, text=True)
    return done.stdout.strip()


def test_green_gate_writes_gits_bytes_for_a_latin1_diff(tmp_path):
    """The green gate's own write_patch call survives a story whose diff
    holds a Latin-1 line, and the patch file holds git's bytes with one
    final newline off."""
    root, run, env, _red = green_ready(tmp_path)
    tree = gate_project.worktree_of(root)
    _latin_notes(tree)
    gate_project.commit_story(root, {}, "the legacy note")

    code, result, _err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]

    patch = Path(result["diff_patch"])
    head = result["sha"]
    assert patch.name == f"diff.{head[:12]}.patch"  # the name does not change
    assert patch.is_absolute() and patch.is_file()  # nor the returned path
    base = _git_out(tree, "merge-base", "develop", "HEAD")
    expected = _git_bytes_less_one_newline(tree, base, head)
    data = patch.read_bytes()
    assert data == expected  # git's bytes, unchanged, the final newline off
    assert LATIN1_LINE in data  # the Latin-1 line, undecoded


def test_review_prepare_writes_gits_bytes_for_a_latin1_diff(tmp_path):
    """Review prepare's write_patch call (``vsdd review prepare code``)
    writes the patch of a diff that holds a Latin-1 line, git's bytes with
    one final newline off."""
    root, tree, base, _run = _ready(tmp_path)
    _latin_notes(tree)
    head = _commit(tree, "the legacy note")

    code, out, err = _vsdd(root, "review", "prepare", "code", "S-9.01", "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["base"] == base and reply["head"] == head
    patch = Path(reply["patch"])
    assert patch.is_file()
    expected = _git_bytes_less_one_newline(tree, base, head)
    data = patch.read_bytes()
    assert data == expected  # git's bytes, unchanged, the final newline off
    assert LATIN1_LINE in data  # the Latin-1 line, undecoded


def test_utf8_world_the_patch_file_is_gits_bytes(tmp_path):
    """The bound, over the landed tests' worlds: a UTF-8 diff writes the
    base's file — gitrun.git's text, one final newline off, encoded (the
    named-range world of test_diffpatch.py included) — an
    empty diff is an empty file, and the name and place do not change. The
    atomic rename is the store's ``write_via_tmp`` and stands untouched, as
    the landed parallel-writers test keeps holding."""
    root, _run = gate_project.make_project(tmp_path)
    head = gate_project.red_commit(root)
    tree = gate_project.worktree_of(root)
    base = _git_out(tree, "merge-base", "develop", "HEAD")

    whole = write_patch(root, STORY, base, head, tree=tree)
    assert whole.endswith(f"diff.{head[:12]}.patch")
    assert Path(whole).is_absolute() and Path(whole).is_file()
    expected = _git_bytes_less_one_newline(tree, base, head)
    data = Path(whole).read_bytes()
    assert data == expected  # git's bytes, the final newline off
    # The bound: for a UTF-8 diff the file is byte for byte the base's — the
    # text the landed readers read, gitrun.git's, encoded.
    assert data == gitrun.git(tree, *_DIFF, base, head).encode("utf-8")
    assert b"sharpen" in data  # the landed world's content, still there

    empty = write_patch(root, STORY, head, head, tree=tree)
    assert Path(empty).read_bytes() == b""  # an empty diff is an empty file


def test_green_gate_writes_the_bases_file_for_a_crlf_diff(tmp_path):
    """The bound where a UTF-8 diff holds a carriage return: the green gate's
    own write_patch call takes a story whose file has CRLF line endings, and
    the patch file is the base's file — the text read of git's bytes, one
    final newline off, encoded — so no ``\\r`` survives and the bytes are not
    git's (C2-1)."""
    root, run, env, _red = green_ready(tmp_path)
    tree = gate_project.worktree_of(root)
    path = tree / "notes" / "win.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"one\r\ntwo\r\n")
    gate_project.commit_story(root, {}, "the windows lines")

    code, result, _err = run_gate(root, "gate", "green", "--story", STORY, "--run", run, env=env)
    assert code == 0 and result["passed"] is True, result["failures"]

    patch = Path(result["diff_patch"])
    head = result["sha"]
    base = _git_out(tree, "merge-base", "develop", "HEAD")
    raw = gitrun.git_bytes(tree, *_DIFF, base, head)
    assert b"+one\r\n+two\r\n" in raw  # the world really holds a CR
    data = patch.read_bytes()
    assert b"\r" not in data  # the text read translated every CR away
    assert data == gitrun.git(tree, *_DIFF, base, head).encode("utf-8")  # the base's file
    # the docstring's pin (co-final-product-47-r2-C1-1): a text read of this
    # file gives exactly ``gitrun.git(...)``'s text, final CRLF included.
    assert patch.read_text(encoding="utf-8") == gitrun.git(tree, *_DIFF, base, head)
    # write_patch itself: the same bytes through the writer's own door.
    again = write_patch(root, STORY, base, head, tree=tree)
    assert Path(again).read_bytes() == data


def test_crlf_without_a_final_newline_writes_the_bases_file(tmp_path):
    """The same bound for a CRLF file with no final newline: write_patch
    writes the base's file, not git's bytes and not the mark's lone final
    ``\\r`` (C2-1)."""
    root, _run = gate_project.make_project(tmp_path)
    tree = gate_project.worktree_of(root)
    path = tree / "notes" / "win2.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"one\r\ntwo\r")
    head = gate_project.commit_story(root, {}, "the window lines, unterminated")
    base = _git_out(tree, "merge-base", "develop", "HEAD")

    whole = write_patch(root, STORY, base, head, tree=tree)
    raw = gitrun.git_bytes(tree, *_DIFF, base, head)
    assert b"+one\r\n+two\r\n" in raw  # the world really holds a CR
    assert b"No newline at end of file" in raw  # and no final newline in the file
    data = Path(whole).read_bytes()
    assert b"\r" not in data
    assert data == gitrun.git(tree, *_DIFF, base, head).encode("utf-8")


def test_a_lone_cr_writes_the_bases_file(tmp_path):
    """The same bound for a file whose line holds a lone ``\\r``: the text
    read turns it into ``\\n``, and the patch file is the base's file
    (C2-1)."""
    root, _run = gate_project.make_project(tmp_path)
    tree = gate_project.worktree_of(root)
    path = tree / "notes" / "mac.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"one\rtwo\n")
    head = gate_project.commit_story(root, {}, "the mac line")
    base = _git_out(tree, "merge-base", "develop", "HEAD")

    whole = write_patch(root, STORY, base, head, tree=tree)
    raw = gitrun.git_bytes(tree, *_DIFF, base, head)
    assert b"+one\rtwo\n" in raw  # the world really holds a lone CR
    data = Path(whole).read_bytes()
    assert b"\r" not in data
    assert data == gitrun.git(tree, *_DIFF, base, head).encode("utf-8")


def test_latin1_crlf_world_gits_bytes_are_kept(tmp_path):
    """Where the base's writer crashed — a Latin-1 line in a CRLF file — the
    file is git's bytes with one final newline off: every ``\\r\\n`` git gave
    stays, undecoded (C2-1)."""
    root, _run = gate_project.make_project(tmp_path)
    tree = gate_project.worktree_of(root)
    path = tree / "legacy" / "win.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"caf\xe9 cr\xe8me\r\nseconde\r\n")
    head = gate_project.commit_story(root, {}, "the legacy windows lines")
    base = _git_out(tree, "merge-base", "develop", "HEAD")

    whole = write_patch(root, STORY, base, head, tree=tree)
    raw = gitrun.git_bytes(tree, *_DIFF, base, head)
    assert b"\r\n" in raw  # the world really holds a CRLF line
    data = Path(whole).read_bytes()
    assert data == (raw[:-1] if raw.endswith(b"\n") else raw)  # one final newline off
    assert b"caf\xe9 cr\xe8me\r\n" in data  # the Latin-1 line and its CRLF, undecoded


def test_a_non_utf8_diff_without_a_final_newline_is_kept_whole(tmp_path, monkeypatch):
    """The other arm of the non-UTF-8 strip's guard (r2-C1-2): the rule --
    one final newline off, when there is one -- holds whole either way.
    ``gitrun.git_bytes`` made to answer ``b'caf\\xe9'`` (a diff that is not
    UTF-8 and carries no final newline), the patch file is those bytes,
    nothing taken off the end."""
    root, _run = gate_project.make_project(tmp_path)
    tree = gate_project.worktree_of(root)
    head = gate_project.red_commit(root)
    base = _git_out(tree, "merge-base", "develop", "HEAD")
    monkeypatch.setattr(gitrun, "git_bytes", lambda *a, **k: b"caf\xe9")
    whole = write_patch(root, STORY, base, head, tree=tree)
    assert Path(whole).read_bytes() == b"caf\xe9"
