"""The close-out round co-final-product-307 (ORCH-1558): the patch the
reviewers are handed is not blinded by git's attributes. ``write_patch``
(``gates/diffpatch.py``) ran ``git diff --no-color --no-ext-diff`` and named
no ``--text``, so a text file that an attribute calls binary read
``Binary files a/<file> and b/<file> differ`` and none of its changed lines
stood in the patch — measured on the round's base (commit 1af379aa, git
2.43.0) through the function itself: the story's own ``.gitattributes``
(``a.txt binary``), the repository's ``.git/info/attributes``, and the
caller's ``GIT_ATTR_SOURCE`` (ORCH-1554's variable, which the product's git
runner passes through: only the repository-locating ``GIT_*`` keys are
stripped) all blinded it, and so did an *untracked* ``.gitattributes``. The
writers read the diff through ``gates/diffpatch.py::read_patch`` — one rule
for both, ``state/handcommits.py::_write_patch`` included, its ``diff-tree
--root`` branch alike — in two readings: the ``--text --no-textconv`` words,
as the evidence's own per-file patch (``gates/gatelib.py``) and the flags
scanner already do, and git's own words for a section whose file git's
binary heuristic calls binary.

Measured on the round's base, the figures the ruling asked for:

* A truly binary file (a 10,240-byte NUL-bearing blob changed beside a CRLF
  text file) under ``--text`` alone: the raw textual diff folds the file's
  whole content into the patch, NUL bytes included — measured 20,862 bytes
  beside the plain form's 241 (``Binary files ... differ``), of the order of
  twice the changed file's bytes — and its non-UTF-8 bytes drag the whole
  patch into the writer's raw branch, the CRLF neighbour's 83 carriage
  returns with it. No reader of the patch file enforces a cap (the product's
  ``EVIDENCE_CAP`` of 8,000 bytes governs the JSON evidence records, which
  carry the patch's *path*, never its bytes), so no stop; the mark's rule
  takes git's own words for such a section — the one ``Binary files`` line —
  and the ``--text`` words for every other section, whose bytes are the
  plain reading's own for a file git reads as text.
* A ``textconv`` attribute reshapes the plain patch to the filter's view
  (case-only rewrites vanish in it); under ``--no-textconv`` the patch
  holds the file's true lines. Clean/smudge filter attributes are silent in
  tree-to-tree diffs — both forms hold the stored bytes.
* The delivery's patch ids are computed by one function,
  ``state/gate_evidence.py::patch_id`` (``git diff base head | git patch-id
  --stable``), behind both sides of every pair: the ``patch_id`` a red or
  re-freeze record stores and the walk and the delivery recompute at the
  mark. The round does not touch it — the words stay the same, so every
  pair agrees as before; the test below pins those words.
"""

from __future__ import annotations

import os
import random
import subprocess
from pathlib import Path

import pytest

from tests.unit.test_verdicts_rest_review import _ready, _vsdd
from vsdd.gates.diffpatch import (
    NUL_PROBE_BYTES,
    _holds_nul,
    _sections,
    read_patch,
    write_patch,
)
from vsdd.state import gitrun
from vsdd.state.gate_evidence import _PATCH_ID_TEXT_ARGV, patch_id, patch_id_of
from vsdd.state.handcommits import _write_patch

STORY = "S-9.01"

#: The invocation's invariant head, shared by every world below.
_INVARIANT = ("diff", "--no-color", "--no-ext-diff")

ATTRIBUTE_LINE = b"+a.txt binary"
CHANGED_LINE = b"+three"


def _git(tree: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(tree), *args], check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def _commit_all(tree: Path, message: str) -> str:
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _commit_named(tree: Path, message: str, *names: str) -> str:
    """Stage and commit only the named paths: an ``.gitattributes`` that
    stays untracked or lands outside the diff's range rides nothing."""
    _git(tree, "add", "--", *names)
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


def _seed(tree: Path) -> str:
    (tree / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    return _commit_named(tree, "seed the text", "a.txt")


def _blinded_story(tree: Path, *, commit_attributes: bool) -> str:
    """The story commit: the text file grows by a line; the attribute file
    rides the commit, is left untracked, or is kept out of the range."""
    (tree / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (tree / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    if commit_attributes:
        return _commit_all(tree, "the story")
    return _commit_named(tree, "the story", "a.txt")


def _attributes_out_of_range(tree: Path) -> str:
    """A later commit whose ``.gitattributes`` the diff's range excludes."""
    (tree / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    return _commit_all(tree, "adds the attributes")


def _read(world: Path, base: str, head: str) -> bytes:
    """The patch file the product's one writer made for the world."""
    return Path(write_patch(world, "probe", base, head, tree=world)).read_bytes()


def _readers_bytes(world: Path, base: str, head: str) -> bytes:
    """Git's own words for the world's diff, the writer's text rule applied
    — the bytes the writer keeps for a patch the ``--text`` reading does
    not turn from."""
    raw = gitrun.git_bytes(world, "diff", "--no-color", "--no-ext-diff", base, head)
    expected = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if expected.endswith(b"\n"):
        expected = expected[:-1]
    return expected


def _blob(seed: int, size: int, nul_at: int = 0) -> bytes:
    """A pseudo-random blob of ``size`` bytes without a NUL byte, but for
    the one at ``nul_at`` — the probe's builder, so a world's bytes are the
    same on every tree."""
    r = random.Random(seed)
    body = bytearray(r.getrandbits(8) for _ in range(size))
    for i in range(len(body)):
        if body[i] == 0:
            body[i] = 1
    body[nul_at] = 0
    return bytes(body)


def _text_lines(count: int) -> str:
    return "".join(f"line {i}\n" for i in range(count))


class _FakeBatchChild:
    """A stand-in ``git cat-file --batch`` child (the bounded blob read of
    ORCH-1678): the query lands in ``sent``, the header answers from the
    planted ``answer`` — ``None`` answers ``<oid> missing`` — and
    ``stdout.read`` hands the body out, its byte count kept in
    ``read_total``."""

    def __init__(self, answer):
        self.answer = answer
        self.sent = b""
        self.read_total = 0
        self.oid = ""
        self.body = b""
        self.mark = 0
        self.missing = False

    # the stdin side
    def write(self, data):
        self.sent += data

    def flush(self):
        pass

    def close(self):
        if self.oid == "" and self.sent:
            self.oid = self.sent.strip().decode("ascii", "replace")
            body = self.answer(self.oid)
            self.missing = body is None
            self.body = b"" if body is None else body

    # the stdout side
    def readline(self):
        if self.missing:
            return self.oid.encode("ascii") + b" missing\n"
        return (self.oid.encode("ascii") + b" blob "
                + str(len(self.body)).encode() + b"\n")

    def read(self, n=-1):
        rest = self.body[self.mark:]
        take = rest if n < 0 else rest[:n]
        self.mark += len(take)
        self.read_total += len(take)
        return take

    def wait(self):
        return 0

    @property
    def stdin(self):
        return self

    @property
    def stdout(self):
        return self


def _batch_serves(answer):
    """A stand-in ``gitrun.cat_file_batch``: it opens a child whose every
    blob query is answered with ``answer(oid)``; the opener and the opened
    children come back."""
    opened: list = []

    def open_child(tree):
        child = _FakeBatchChild(answer)
        opened.append(child)
        return child

    return open_child, opened


def test_a_gitattributes_of_the_story_s_own_tree_does_not_blind_the_patch(tmp_path):
    """World 1, the story's own commit: the changed line stands in the
    patch whatever the attribute the very commit lands says about the file."""
    world = tmp_path / "world-a"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    head = _blinded_story(world, commit_attributes=True)

    data = _read(world, base, head)
    assert ATTRIBUTE_LINE in data  # the attributes line stands, as before
    assert CHANGED_LINE in data  # ORCH-1558: the changed line, no longer blinded
    assert b"Binary files a/a.txt and b/a.txt differ" not in data


def test_info_attributes_do_not_blind_the_patch(tmp_path):
    """World 2: a file under the git directory (``.git/info/attributes``)
    blinds the base's patch and not the mark's."""
    world = tmp_path / "world-b"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    (world / ".git" / "info").mkdir(exist_ok=True)
    (world / ".git" / "info" / "attributes").write_text("a.txt binary\n", encoding="utf-8")
    head = _blinded_story(world, commit_attributes=False)

    data = _read(world, base, head)
    assert CHANGED_LINE in data
    assert b"Binary files a/a.txt and b/a.txt differ" not in data


def test_git_attr_source_of_the_callers_shell_does_not_blind_the_patch(tmp_path):
    """World 3 (the variable is ORCH-1554's; played, not built): the
    caller's ``GIT_ATTR_SOURCE`` names a commit whose ``.gitattributes``
    holds the line. The product's runner passes the caller's shell
    variables through (only the repository-locating keys are stripped), and
    the mark shows the changed line all the same."""
    world = tmp_path / "world-c"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    head = _blinded_story(world, commit_attributes=False)
    source = _attributes_out_of_range(world)

    previous = os.environ.get("GIT_ATTR_SOURCE")
    os.environ["GIT_ATTR_SOURCE"] = source
    try:
        data = _read(world, base, head)
    finally:
        if previous is None:
            os.environ.pop("GIT_ATTR_SOURCE", None)
        else:
            os.environ["GIT_ATTR_SOURCE"] = previous
    assert CHANGED_LINE in data
    assert b"Binary files a/a.txt and b/a.txt differ" not in data


def test_an_untracked_gitattributes_does_not_blind_the_patch(tmp_path):
    """The base's patch obeyed even an untracked ``.gitattributes`` —
    attributes are read from the worktree whatever its tracked state; the
    mark shows the changed line."""
    world = tmp_path / "world-d"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    (world / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_named(world, "the story", "a.txt")

    data = _read(world, base, head)
    assert CHANGED_LINE in data
    assert b"Binary files a/a.txt and b/a.txt differ" not in data


def test_a_truly_binary_file_keeps_gits_one_binary_line(tmp_path):
    """A file that holds a NUL byte keeps git's own words: the patch's
    bytes are git's own diff's bytes under the writer's text rule, the one
    ``Binary files`` line stands, and no NUL folds into the patch — the
    bound of ORCH-1558's second pass, where the raw ``--text`` fold of the
    interim form wrote the file's whole content into the patch. (Named for
    what it holds after the third pass: git's one line, not a raw diff.)"""
    world = tmp_path / "world-bin"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    span = range(100_000)
    (world / "blob.bin").write_bytes(bytes([0 if i % 7 == 0 else (i * 31) % 256 for i in span]))
    base = _commit_all(world, "the binary base")
    (world / "blob.bin").write_bytes(bytes([0 if i % 5 == 0 else (i * 17) % 256 for i in span]))
    head = _commit_all(world, "the binary story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)  # git's own words' bytes
    assert b"Binary files a/blob.bin and b/blob.bin differ" in data
    assert b"\x00" not in data


def test_a_crlf_text_file_beside_a_binary_file_gives_the_bases_bytes(tmp_path):
    """A CRLF text file beside a NUL-bearing binary file, no attribute
    anywhere: the merged patch decodes as UTF-8 — the binary section is
    git's own one line — so the text rule reaches the CRLF file's carriage
    returns too, and the patch is the base's byte for byte. The interim
    ``--text`` fold wrote the whole patch raw: it failed UTF-8 and kept the
    CRLF file's ``\\r`` bytes (83 measured)."""
    world = tmp_path / "world-crlf"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "crlf.txt").write_bytes(b"alpha\r\nbeta\r\n")
    (world / "blob.bin").write_bytes(bytes(range(256)) * 40)
    base = _commit_all(world, "the seed")
    (world / "crlf.txt").write_bytes(b"alpha\r\nbeta\r\ngamma\r\n")
    (world / "blob.bin").write_bytes((bytes(range(256)) * 40)[::-1])
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)  # the base's bytes
    assert b"\r" not in data  # the text rule reaches the CRLF section
    assert b"Binary files a/blob.bin and b/blob.bin differ" in data
    assert b"\x00" not in data


def test_a_text_file_under_binary_beside_a_nul_file_shows_its_lines(tmp_path):
    """Both rules side by side in one patch: a text file the attribute
    calls binary shows its changed line (no NUL in it — ``--text`` wins),
    the NUL-bearing file beside it keeps git's own one line, and no NUL
    folds into the patch."""
    world = tmp_path / "world-mixed"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (world / "blob.bin").write_bytes(bytes(range(256)) * 40)
    base = _commit_all(world, "the seed")
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    (world / "blob.bin").write_bytes((bytes(range(256)) * 40)[::-1])
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert CHANGED_LINE in data
    assert b"Binary files a/blob.bin and b/blob.bin differ" in data
    assert b"Binary files a/a.txt and b/a.txt differ" not in data
    assert b"\x00" not in data


def test_a_world_without_an_attribute_moves_not_a_byte(tmp_path):
    """The bound: where no attribute speaks, the patch is byte for byte the
    base's — git's diff under the old words, the text reader's rule
    applied. Beside it, the textconv world: the patch holds the file's true
    lines, no filter's view (``--no-textconv``), and a clean/smudge filter
    attribute stays silent in a tree-to-tree diff."""
    world = tmp_path / "world-plain"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_named(world, "the story", "a.txt")

    data = _read(world, base, head)
    raw = gitrun.git_bytes(world, *_INVARIANT, base, head)
    expected = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if expected.endswith(b"\n"):
        expected = expected[:-1]
    assert data == expected  # not a byte moves

    textconv = tmp_path / "world-textconv"
    textconv.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(textconv)], check=True)
    (textconv / ".gitattributes").write_text("*.txt diff=lower\n", encoding="utf-8")
    (textconv / "a.txt").write_text("Apple\nBanana\n", encoding="utf-8")
    _commit_all(textconv, "seed")
    base_t = _git(textconv, "rev-parse", "HEAD")
    (textconv / "a.txt").write_text("APPLE\nBANANA\nPEAR\n", encoding="utf-8")
    _git(textconv, "config", "diff.lower.textconv", "od -c")
    head_t = _commit_named(textconv, "the story", "a.txt")

    marked = _read(textconv, base_t, head_t)
    assert b"-Apple" in marked and CHANGED_LINE not in marked and b"+PEAR" in marked
    assert b"od -c" not in marked and b"Binary files" not in marked


def test_the_deliverys_patch_id_pair_words_stand(tmp_path):
    """The pair of patch ids the delivery compares is written by one
    function on both sides — ``gate_evidence.patch_id``, the diff read in
    the fixed words no configuration and no attribute moves (the home's own
    ``_PATCH_ID_TEXT_ARGV``, read here instead of a copy) and hashed with
    its whitespace kept by the home's own hash (ORCH-1868;
    co-final-product-369-C1-1). The words this round leaves standing: the
    id is not git's ``--stable`` id of the plain form — that id folded away
    every change of whitespace and every change a view hides — even where
    an attribute speaks, and the patch file's own bytes are no input to it.
    (The former assertion, that the id equals the ``--stable`` id of the
    plain ``git diff`` bytes, is the old rule ORCH-1868 replaces.)"""
    world = tmp_path / "world-id"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    head = _blinded_story(world, commit_attributes=True)

    diff = gitrun.git_bytes(world, *_PATCH_ID_TEXT_ARGV, base, head)
    expected = patch_id_of(diff)  # the home's own hash of the fixed words
    assert patch_id(world, base, head) == expected
    plain = gitrun.git_bytes(world, "diff", base, head)  # the plain words
    # co-final-product-369-C2-4, ruling (T6): the home's own hash of the
    # plain, view-shaped bytes, not git's 40-hex `patch-id` id — an
    # inequality against that could not fail under the home's 64-hex answer
    assert patch_id(world, base, head) != patch_id_of(plain), \
        "a change the attribute's view hides is not folded into the covered id"


def test_hand_commit_patches_show_the_changed_lines(tmp_path):
    """The hand commits' writer names the two options too, its parent diff
    (world 1's shape, met where the writer's git reads it, by ``git_at``)
    and its ``diff-tree --root`` branch (a parentless commit whose tree
    carries the attribute) alike."""
    root, tree, _base, _run = _ready(tmp_path)
    _seed(tree)
    (tree / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (tree / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "the blind story")
    head = _git(tree, "rev-parse", "HEAD")

    written = _write_patch(root, head, STORY, git_at=tree)
    data = Path(written).read_bytes()
    assert CHANGED_LINE in data
    assert b"Binary files a/a.txt and b/a.txt differ" not in data
    assert Path(written).name == f"hand.{head[:12]}.patch"

    # The root-commit branch: a parentless commit, in a tree of its own the
    # writer is pointed at by ``git_at``.
    mini = tmp_path / "mini-root"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (mini / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"+one" in root_patch and b"+two" in root_patch
    assert b"Binary files" not in root_patch


def test_hand_commit_patches_show_true_lines_not_the_filters_view(tmp_path):
    """The hand writer names ``--no-textconv`` in both branches: a
    repo-local ``diff.lower.textconv`` that lowercases its file argument
    leaves the true lines standing — ``-Apple`` and ``+APPLE`` in the
    parent diff of a case-only change, where the filter's view would fold
    the change away. In the ``diff-tree --root`` branch the ``+APPLE``
    assertion is a guard that guards nothing against the filter: plumbing
    applies no textconv unless it is asked, so ``--no-textconv`` is inert
    there and the assertion holds with it and without it (kept)."""
    root, tree, _base, _run = _ready(tmp_path)
    lower = tmp_path / "lower.sh"
    lower.write_text("#!/bin/sh\ntr A-Z a-z <\"$1\"\n", encoding="utf-8")
    lower.chmod(0o755)
    (tree / ".gitattributes").write_text("*.txt diff=lower\n", encoding="utf-8")
    (tree / "a.txt").write_text("Apple\nBanana\n", encoding="utf-8")
    _commit_named(tree, "the seed", ".gitattributes", "a.txt")
    _git(tree, "config", "diff.lower.textconv", str(lower))
    (tree / "a.txt").write_text("APPLE\nBANANA\n", encoding="utf-8")
    head = _commit_named(tree, "the case-only story", "a.txt")

    data = Path(_write_patch(root, head, STORY, git_at=tree)).read_bytes()
    assert b"-Apple" in data and b"+APPLE" in data

    mini = tmp_path / "mini-lower"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / ".gitattributes").write_text("*.txt diff=lower\n", encoding="utf-8")
    (mini / "a.txt").write_text("APPLE\nBANANA\n", encoding="utf-8")
    _git(mini, "config", "diff.lower.textconv", str(lower))
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"+APPLE" in root_patch and b"+apple" not in root_patch


def test_hand_commit_patch_keeps_gits_words_for_a_nul_file(tmp_path):
    """The hand writer's NUL bound, both branches: a file that holds a NUL
    byte keeps git's own ``Binary files`` line and no NUL folds into the
    patch; a CRLF text file beside it keeps the text rule — where the
    interim ``--text`` fold wrote the whole body raw, NUL and carriage
    returns included."""
    root, tree, _base, _run = _ready(tmp_path)
    (tree / "blob.bin").write_bytes(bytes(range(256)) * 8)
    (tree / "crlf.txt").write_bytes(b"alpha\r\nbeta\r\n")
    _commit_named(tree, "the seed", "blob.bin", "crlf.txt")
    (tree / "blob.bin").write_bytes((bytes(range(256)) * 8)[::-1])
    (tree / "crlf.txt").write_bytes(b"alpha\r\nbeta\r\ngamma\r\n")
    head = _commit_named(tree, "the story", "blob.bin", "crlf.txt")

    data = Path(_write_patch(root, head, STORY, git_at=tree)).read_bytes()
    assert b"Binary files a/blob.bin and b/blob.bin differ" in data
    assert b"\x00" not in data
    assert b"\r" not in data  # the CRLF neighbour's section, through the text rule

    mini = tmp_path / "mini-bin"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / "blob.bin").write_bytes(bytes(range(256)) * 8)
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"Binary files /dev/null and b/blob.bin differ" in root_patch
    assert b"\x00" not in root_patch


def test_hand_commit_patch_shows_a_text_files_lines_beside_a_nul_file(tmp_path):
    """The hand writer, one rule with the review's patch: a text file the
    attribute calls binary, beside a NUL-bearing file — the text file's
    changed line stands, the NUL file keeps git's own line, no NUL folds
    into the patch."""
    root, tree, _base, _run = _ready(tmp_path)
    (tree / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (tree / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (tree / "blob.bin").write_bytes(bytes(range(256)) * 8)
    _commit_named(tree, "the seed", ".gitattributes", "a.txt", "blob.bin")
    (tree / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    (tree / "blob.bin").write_bytes((bytes(range(256)) * 8)[::-1])
    head = _commit_named(tree, "the story", "a.txt", "blob.bin")

    data = Path(_write_patch(root, head, STORY, git_at=tree)).read_bytes()
    assert CHANGED_LINE in data
    assert b"Binary files a/blob.bin and b/blob.bin differ" in data
    assert b"Binary files a/a.txt and b/a.txt differ" not in data
    assert b"\x00" not in data


def test_review_prepare_shows_the_changed_lines_under_an_attribute(tmp_path):
    """One real review prepare (``vsdd review prepare code``): the patch a
    reviewer is handed shows the changed lines of a text file an attribute
    of the story's own tree calls binary."""
    root, tree, _base, _run = _ready(tmp_path)
    _seed(tree)
    (tree / ".gitattributes").write_text("a.txt binary\n", encoding="utf-8")
    (tree / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    _git(tree, "add", "-A")
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "the story")
    head = _git(tree, "rev-parse", "HEAD")

    import json

    code, out, err = _vsdd(root, "review", "prepare", "code", STORY, "--json")
    assert code == 0, (out, err)
    reply = json.loads(out)
    assert reply["head"] == head
    data = Path(reply["patch"]).read_bytes()
    assert ATTRIBUTE_LINE in data  # the story's attribute, as a line of the diff
    assert CHANGED_LINE in data  # the reviewer reads the change
    assert b"Binary files a/a.txt and b/a.txt differ" not in data


# --- the third pass (ORCH-1677, co-final-product-307-C2-1, -C2-2, -C2-3) ---


def _cr_world(tmp_path: Path, name: str, sep: bytes):
    """The report's b_cr_header world with the separator played: a NUL
    bearing file whose bytes hold a lone carriage return (or a line feed)
    before the words ``diff --git a/q b/q``, beside a CRLF text file that
    grows by a line, no attribute anywhere. Fixed identity and dates are
    not needed; the bytes are the probe's."""
    world = tmp_path / name
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "x.bin").write_bytes(b"\x00zz" + sep + b"diff --git a/q b/q\nrest\n")
    (world / "c.txt").write_bytes(b"one\r\ntwo\r\n")
    base = _commit_all(world, "the seed")
    (world / "x.bin").write_bytes(b"\x00yy" + sep + b"diff --git a/q b/q\nrest\n")
    (world / "c.txt").write_bytes(b"one\r\ntwo\r\nthree\r\n")
    head = _commit_all(world, "the story")
    return world, base, head


def test_a_carriage_return_before_a_header_opens_no_section(tmp_path):
    """World b_cr_header of the round's report, the gate writer: git's
    patch lines end only at a line feed, so the lone carriage return in
    the NUL file's raw ``--text`` form opens no section and the two
    readings pair. The interim form split at the carriage return, counted
    one section more than git's own words and handed the raw fold: 264
    bytes with two NUL on the mark where the base wrote 210 with git's
    one ``Binary files`` line."""
    world, base, head = _cr_world(tmp_path, "world-cr-header", b"\r")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/x.bin and b/x.bin differ" in data
    assert b"\x00" not in data
    assert b"\r" not in data


def test_a_line_feed_before_a_header_stays_the_bases_bytes(tmp_path):
    """Guard beside the carriage-return world (b_nl_header): a line feed
    before ``diff --git `` opened no false section in any pass — the
    bytes are the base's on it and stay the base's."""
    world, base, head = _cr_world(tmp_path, "world-nl-header", b"\n")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/x.bin and b/x.bin differ" in data
    assert b"\x00" not in data


def test_the_hand_writer_reads_the_carriage_return_world(tmp_path):
    """The hand writer, both branches, world b_cr_header: the parent diff
    and the ``diff-tree --root`` patch keep git's one ``Binary files``
    line for the NUL file and the CRLF neighbour's section through the
    text rule — no NUL and no carriage return in the patch."""
    root, tree, _base, _run = _ready(tmp_path)
    (tree / "x.bin").write_bytes(b"\x00zz\rdiff --git a/q b/q\nrest\n")
    (tree / "c.txt").write_bytes(b"one\r\ntwo\r\n")
    _commit_named(tree, "the seed", "x.bin", "c.txt")
    (tree / "x.bin").write_bytes(b"\x00yy\rdiff --git a/q b/q\nrest\n")
    (tree / "c.txt").write_bytes(b"one\r\ntwo\r\nthree\r\n")
    head = _commit_named(tree, "the story", "x.bin", "c.txt")

    data = Path(_write_patch(root, head, STORY, git_at=tree)).read_bytes()
    assert b"Binary files a/x.bin and b/x.bin differ" in data
    assert b"+three" in data  # the CRLF neighbour's section, through the text rule
    assert b"\x00" not in data
    assert b"\r" not in data

    mini = tmp_path / "mini-cr"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / "x.bin").write_bytes(b"\x00zz\rdiff --git a/q b/q\nrest\n")
    (mini / "c.txt").write_bytes(b"one\r\ntwo\r\n")
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"Binary files /dev/null and b/x.bin differ" in root_patch
    assert b"\x00" not in root_patch
    assert b"\r" not in root_patch


def test_a_hiding_textconv_leaves_the_true_lines_beside_a_nul_file(tmp_path):
    """World a_textconv_hides_plus_binary: a ``diff=lower`` driver hides a
    case-only change, and a NUL-bearing ``icon.png`` changes beside it.
    Git's own words carry no section for the text file, so the interim
    form handed the whole ``--text`` fold: 20,847 bytes with the NUL
    file's content raw where the base wrote 108 with git's one
    ``Binary files`` line. Paired by their header lines, the text file's
    ``--text`` words stand and the NUL file keeps git's own line."""
    world = tmp_path / "world-hide-plus-binary"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    lower = tmp_path / "lower.sh"
    lower.write_text("#!/bin/sh\ntr A-Z a-z <\"$1\"\n", encoding="utf-8")
    lower.chmod(0o755)
    (world / "t.txt").write_text("Apple\npear\n", encoding="utf-8")
    (world / ".gitattributes").write_text("*.txt diff=lower\n", encoding="utf-8")
    (world / "icon.png").write_bytes(_blob(1, 10_240))
    _commit_all(world, "the seed")
    base = _git(world, "rev-parse", "HEAD")
    _git(world, "config", "diff.lower.textconv", str(lower))
    (world / "t.txt").write_text("APPLE\npear\n", encoding="utf-8")
    (world / "icon.png").write_bytes(_blob(2, 10_240))
    head = _commit_named(world, "the story", "t.txt", "icon.png")

    data = _read(world, base, head)
    assert b"-Apple" in data and b"+APPLE" in data
    assert b"Binary files a/icon.png and b/icon.png differ" in data
    assert b"\x00" not in data


def test_the_hand_writer_and_the_hiding_textconv(tmp_path):
    """The hand writer, world a_textconv_hides_plus_binary: the parent
    diff shows the case-only change and keeps git's one line for the NUL
    file (red first: the interim form folded 20,960 bytes raw); the
    ``diff-tree --root`` branch is a guard green on the mark — plumbing
    applies no textconv, so git's own words carry every section there."""
    root, tree, _base, _run = _ready(tmp_path)
    lower = tmp_path / "lower.sh"
    lower.write_text("#!/bin/sh\ntr A-Z a-z <\"$1\"\n", encoding="utf-8")
    lower.chmod(0o755)
    (tree / "t.txt").write_text("Apple\npear\n", encoding="utf-8")
    (tree / ".gitattributes").write_text("*.txt diff=lower\n", encoding="utf-8")
    (tree / "icon.png").write_bytes(_blob(1, 10_240))
    _commit_named(tree, "the seed", "t.txt", ".gitattributes", "icon.png")
    _git(tree, "config", "diff.lower.textconv", str(lower))
    (tree / "t.txt").write_text("APPLE\npear\n", encoding="utf-8")
    (tree / "icon.png").write_bytes(_blob(2, 10_240))
    head = _commit_named(tree, "the story", "t.txt", "icon.png")

    data = Path(_write_patch(root, head, STORY, git_at=tree)).read_bytes()
    assert b"-Apple" in data and b"+APPLE" in data
    assert b"Binary files a/icon.png and b/icon.png differ" in data
    assert b"\x00" not in data

    mini = tmp_path / "mini-hide"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / "t.txt").write_text("Apple\npear\n", encoding="utf-8")
    (mini / ".gitattributes").write_text("*.txt diff=lower\n", encoding="utf-8")
    _git(mini, "config", "diff.lower.textconv", str(lower))
    (mini / "icon.png").write_bytes(_blob(1, 10_240))
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"+Apple" in root_patch  # the true lines: plumbing asks no textconv
    assert b"Binary files /dev/null and b/icon.png differ" in root_patch
    assert b"\x00" not in root_patch


def _hidden_nul_world(tmp_path: Path, name: str, *, beside: bool):
    """The report's a_textconv_hides_nul worlds: a 3,000-byte NUL-bearing
    file whose change a ``diff=const`` driver's one constant line hides."""
    world = tmp_path / name
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    const = tmp_path / "const.sh"
    const.write_text("#!/bin/sh\necho same\n", encoding="utf-8")
    const.chmod(0o755)
    (world / "x.bin").write_bytes(_blob(1, 3_000))
    (world / ".gitattributes").write_text("*.bin diff=const\n", encoding="utf-8")
    if beside:
        (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    _commit_named(world, "the seed", "x.bin", ".gitattributes", *(("a.txt",) if beside else ()))
    base = _git(world, "rev-parse", "HEAD")
    _git(world, "config", "diff.const.textconv", str(const))
    (world / "x.bin").write_bytes(_blob(2, 3_000))
    if beside:
        (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
        head = _commit_named(world, "the story", "x.bin", "a.txt")
    else:
        head = _commit_named(world, "the story", "x.bin")
    return world, base, head


def test_a_hidden_nul_file_answers_gits_binary_line_beside_a_text_change(tmp_path):
    """World a_textconv_hides_nul, the gate writer: the driver's view
    hides the NUL file's change and git's own words name the file nowhere,
    so the interim form folded its 3,000 bytes raw (6,297 where the base
    wrote 113). The third reading — the base argv with ``--no-textconv``,
    asked once — answers for the section: git's one ``Binary files`` line,
    the text file's change beside it, no NUL."""
    world, base, head = _hidden_nul_world(tmp_path, "world-hidden-nul", beside=True)

    data = _read(world, base, head)
    assert b"+three" in data
    assert b"Binary files a/x.bin and b/x.bin differ" in data
    assert b"\x00" not in data


def test_a_hidden_nul_file_alone_answers_gits_binary_line(tmp_path):
    """World a_textconv_hides_nul_alone: git's own words are empty where
    the filter hides the whole change, so nothing pairs and the third
    reading answers alone — the patch is the one ``Binary files`` line's
    section, no NUL, where the interim form wrote 6,183 bytes raw."""
    world, base, head = _hidden_nul_world(tmp_path, "world-hidden-alone", beside=False)

    data = _read(world, base, head)
    assert b"Binary files a/x.bin and b/x.bin differ" in data
    assert data.count(b"diff --git ") == 1  # the one file, git's one line
    assert b"\x00" not in data


def test_the_hand_writer_reads_the_hidden_nul_file_worlds(tmp_path):
    """The hand writer, the worlds of the hiding driver: the parent diff
    takes the third reading's words for the hidden NUL file (red first:
    6,410 and 6,296 raw on the mark); the ``diff-tree --root`` branch is a
    guard green on the mark, plumbing asking no textconv."""
    root, tree, _base, _run = _ready(tmp_path)
    const = tmp_path / "const.sh"
    const.write_text("#!/bin/sh\necho same\n", encoding="utf-8")
    const.chmod(0o755)
    (tree / "x.bin").write_bytes(_blob(1, 3_000))
    (tree / ".gitattributes").write_text("*.bin diff=const\n", encoding="utf-8")
    _commit_named(tree, "the seed", "x.bin", ".gitattributes")
    _git(tree, "config", "diff.const.textconv", str(const))
    (tree / "x.bin").write_bytes(_blob(2, 3_000))
    head = _commit_named(tree, "the story", "x.bin")

    data = Path(_write_patch(root, head, STORY, git_at=tree)).read_bytes()
    assert b"Binary files a/x.bin and b/x.bin differ" in data
    assert b"\x00" not in data

    mini = tmp_path / "mini-const"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / ".gitattributes").write_text("*.bin diff=const\n", encoding="utf-8")
    _git(mini, "config", "diff.const.textconv", str(const))
    (mini / "x.bin").write_bytes(_blob(1, 3_000))
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"Binary files /dev/null and b/x.bin differ" in root_patch
    assert b"\x00" not in root_patch


def test_a_deleted_nul_file_keeps_gits_words(tmp_path):
    """A story deletes a 50,000-byte NUL-bearing file beside a CRLF text
    file that gains a line, no attribute anywhere, both writers: the bytes
    are git's own words under the text rule, the one
    ``Binary files a/logo.png and /dev/null differ`` line stands, and no
    NUL and no carriage return folds in. The older side of the index
    line's NUL rule is what holds this — the younger side is all zeros
    here."""
    world = tmp_path / "world-delete"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "logo.png").write_bytes(_blob(4, 50_000))
    (world / "c.txt").write_bytes(b"one\r\ntwo\r\n")
    base = _commit_all(world, "the seed")
    _git(world, "rm", "-q", "logo.png")
    (world / "c.txt").write_bytes(b"one\r\ntwo\r\nthree\r\n")
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/logo.png and /dev/null differ" in data
    assert b"\x00" not in data
    assert b"\r" not in data

    root, tree, _tbase, _run = _ready(tmp_path)
    (tree / "logo.png").write_bytes(_blob(4, 50_000))
    (tree / "c.txt").write_bytes(b"one\r\ntwo\r\n")
    _commit_named(tree, "the seed", "logo.png", "c.txt")
    _git(tree, "rm", "-q", "logo.png")  # stages the deletion itself
    (tree / "c.txt").write_bytes(b"one\r\ntwo\r\nthree\r\n")
    head_t = _commit_named(tree, "the story", "c.txt")

    hand = Path(_write_patch(root, head_t, STORY, git_at=tree)).read_bytes()
    assert b"Binary files a/logo.png and /dev/null differ" in hand
    assert b"\x00" not in hand
    assert b"\r" not in hand


def test_a_nul_file_replaced_by_text_keeps_gits_words(tmp_path):
    """A NUL-bearing file replaced by plain text depends on the same rule:
    the older blob holds the NUL byte, git's own words answer the one
    ``Binary files`` line, and the patch is the base's."""
    world = tmp_path / "world-to-text"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "x.dat").write_bytes(_blob(5, 3_000))
    base = _commit_all(world, "the seed")
    (world / "x.dat").write_text("now text\nline two\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/x.dat and b/x.dat differ" in data
    assert b"\x00" not in data


def test_an_added_nul_file_keeps_gits_words(tmp_path):
    """The gate writer's added NUL file: the younger side of the index
    line's NUL rule (the older side is all zeros here) keeps git's one
    ``Binary files /dev/null and b/<file> differ`` line, where the raw
    ``--text`` fold would write the 4,096 bytes into the patch."""
    world = tmp_path / "world-add"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    base = _seed(world)
    (world / "new.png").write_bytes(_blob(3, 4_096))
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files /dev/null and b/new.png differ" in data
    assert b"\x00" not in data


def test_the_probe_bound_of_eight_thousand_bytes(tmp_path):
    """The probe's bound is git's own: the 8,000th byte (offset 7,999)
    still makes the section binary without an attribute — git's one line,
    the base's bytes; the 8,001st (offset 8,000) does not, so a text file
    under a ``binary`` attribute whose only NUL byte stands there keeps
    its ``--text`` words and its changed line stands in the patch.
    Measured on the base and on the mark
    (out/the-probes-bound-worlds.txt)."""
    world = tmp_path / "world-7999"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "x.dat").write_bytes(_blob(1, 9_000, nul_at=7_999))
    base = _commit_all(world, "the seed")
    (world / "x.dat").write_bytes(_blob(2, 9_000, nul_at=7_999))
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/x.dat and b/x.dat differ" in data

    attrs = tmp_path / "world-attr-8000"
    attrs.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(attrs)], check=True)

    def body(first: str) -> bytes:
        return (first + "\n" + _text_lines(1_000)).encode()[:8_000] + b"\x00\ntail\n"

    (attrs / "x.dat").write_bytes(body("one"))
    (attrs / ".gitattributes").write_text("*.dat binary\n", encoding="utf-8")
    base_a = _commit_all(attrs, "the seed")
    (attrs / "x.dat").write_bytes(body("ONE"))
    head_a = _commit_all(attrs, "the story")

    marked = _read(attrs, base_a, head_a)
    assert b"-one" in marked and b"+ONE" in marked
    assert b"Binary files a/x.dat" not in marked


def test_a_fault_of_the_blob_read_rises(monkeypatch, tmp_path):
    """The catch of the blob read is gone (the ruling's (Q4)(a)): a fault
    of the ``cat-file`` read leaves the reader as
    :func:`state.gitrun.git_bytes` raised it — the writer cannot tell what
    it would write, and its callers already meet the git error for an
    unknown commit. Held by a planted fault; the branch for an all-zero id
    stays, an added or deleted file's missing side naming no blob."""
    from vsdd.state.gitrun import GitError

    plain = (b"diff --git a/f b/f\nindex 1234567..89abcde 100644\n"
             b"Binary files a/f and b/f differ\n")
    forced = (b"diff --git a/f b/f\nindex 1234567..89abcde 100644\n"
              b"@@ -1 +1 @@\n-raw\n+fold\n")

    def faulty(tree, *args):
        if "--text" in args:
            return forced
        return plain

    monkeypatch.setattr(gitrun, "git_bytes", faulty)
    open_child, _opened = _batch_serves(lambda oid: None)  # <oid> missing
    monkeypatch.setattr(gitrun, "cat_file_batch", open_child)
    with pytest.raises(GitError):
        read_patch(tmp_path,
                   ("diff", "--no-color", "--no-ext-diff", "a", "b"),
                   ("diff", "--no-color", "--no-ext-diff", "--text",
                    "--no-textconv", "a", "b"))


def test_sections_split_on_line_feeds_only_and_keep_the_preamble():
    """The splitter's own shape: a section opens at a line start that
    follows a line feed and at no other byte — a lone carriage return in a
    blob's raw ``--text`` form opens no section — and what stands before
    the first header is measured with the sections, never dropped."""
    patch = (b"noise before the first header\n"
             b"diff --git a/x b/x\nindex 1111111..2222222 100644\n"
             b"+one\r\n+two\rdiff --git a/y b/y\n"
             b"diff --git a/y b/y\nindex 3333333..4444444 100644\n+z\n")
    preamble, sections = _sections(patch)
    assert preamble == b"noise before the first header\n"
    assert len(sections) == 2  # the carriage return opened no section
    assert sections[0].startswith(b"diff --git a/x b/x\n")
    assert b"+two\rdiff --git a/y b/y\n" in sections[0]  # a mid-line word, no section
    assert sections[1].startswith(b"diff --git a/y b/y\n")
    assert preamble + b"".join(sections) == patch


def test_the_filtered_reading_is_asked_once_a_call(monkeypatch):
    """Two NUL-bearing files that a hiding driver leaves out of git's own
    words, a text file it hides beside them whose NUL-less section keeps
    its ``--text`` words — the filtered reading's own answer for that
    header stands beside them and is refused — and a third file git's own
    words do carry: the filtered reading (the base argv with
    ``--no-textconv``) is asked once for the whole call, each hidden
    NUL-bearing file's section takes git's own words from it, and the
    ``--text`` reading's preamble stands in the patch."""
    plain = (b"diff --git a/kept b/kept\nindex 1111111..2222222 100644\n"
             b"--- a/kept\n+++ b/kept\n@@ -1 +1 @@\n-old\n+new\n")
    forced = (b"a forced preamble\n"
              b"diff --git a/one.bin b/one.bin\nindex 3333333..4444444 100644\n"
              b"raw one\x00\n"
              b"diff --git a/two.bin b/two.bin\nindex 5555555..6666666 100644\n"
              b"raw two\x00\n"
              b"diff --git a/hid b/hid\nindex 7777777..8888888 100644\n"
              b"--- a/hid\n+++ b/hid\n@@ -1 +1 @@\n-Apple\n+APPLE\n"
              b"diff --git a/kept b/kept\nindex 1111111..2222222 100644\n"
              b"--- a/kept\n+++ b/kept\n@@ -1 +1 @@\n-old\n+new\n")
    filtered = (b"diff --git a/hid b/hid\nindex 7777777..8888888 100644\n"
                b"Binary files a/hid and b/hid differ\n"
                b"diff --git a/one.bin b/one.bin\nindex 3333333..4444444 100644\n"
                b"Binary files a/one.bin and b/one.bin differ\n"
                b"diff --git a/two.bin b/two.bin\nindex 5555555..6666666 100644\n"
                b"Binary files a/two.bin and b/two.bin differ\n")
    seen = []

    def dispatched(tree, *args):
        seen.append(args)
        if "--text" in args:
            return forced
        if "--no-textconv" in args:
            return filtered
        return plain

    def blobish(oid: str):
        # The blobs of the two NUL-bearing files (3333333, 5555555, ...)
        # hold a NUL byte; the hidden text file's blobs (7777777, ...)
        # hold none — git's own heuristic, so its section is no concern
        # of the further reading. Answered through the bounded read's
        # ``cat-file --batch`` child (ORCH-1678).
        return b"\x00" if oid[:1] in ("3", "5") else b"text"

    monkeypatch.setattr(gitrun, "git_bytes", dispatched)
    open_child, _opened = _batch_serves(blobish)
    monkeypatch.setattr(gitrun, "cat_file_batch", open_child)
    merged = read_patch("tree",
                        ("diff", "--no-color", "--no-ext-diff", "a", "b"),
                        ("diff", "--no-color", "--no-ext-diff", "--text",
                         "--no-textconv", "a", "b"))

    thirds = [args for args in seen if "--no-textconv" in args and "--text" not in args]
    assert len(thirds) == 1  # one further reading, asked once for both files
    assert merged.startswith(b"a forced preamble\n")
    assert (b"Binary files a/one.bin and b/one.bin differ" in merged
            and b"Binary files a/two.bin and b/two.bin differ" in merged)
    assert b"\x00" not in merged
    assert b"--- a/kept\n+++ b/kept\n@@ -1 +1 @@\n-old\n+new\n" in merged
    assert b"raw one" not in merged and b"raw two" not in merged
    # The hidden NUL-less file keeps its --text words: the further
    # reading's answer for the header stands beside them, unconsulted.
    assert b"--- a/hid\n+++ b/hid\n@@ -1 +1 @@\n-Apple\n+APPLE\n" in merged
    assert b"Binary files a/hid and b/hid differ" not in merged


def _ruled(raw: bytes) -> bytes:
    """The writer's text rule (WB-flags-core-7) on git's raw bytes."""
    expected = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if expected.endswith(b"\n"):
        expected = expected[:-1]
    return expected


def _roots_body(world: Path, commit: str) -> bytes:
    """The hand writer's ``diff-tree --root`` form, the text rule applied:
    the bytes a parentless commit's patch keeps."""
    raw = gitrun.git_bytes(world, "diff-tree", "--root", "-p",
                           "--no-commit-id", "--no-color", commit)
    return _ruled(raw)


def _commit_index(tree: Path, message: str) -> str:
    """Commit the index as it stands: a staged gitlink (`update-index
    --cacheinfo`) names a sub whose worktree directory no one created, so
    the whole-worktree ``git add -A`` of the other helpers must not run."""
    _git(tree, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
    return _git(tree, "rev-parse", "HEAD")


# --- the fourth-round guards of the ruling's (P1)(4), no attribute anywhere


def test_a_pure_rename_of_a_nul_file_beside_a_nul_change_keeps_the_bases_bytes(tmp_path):
    """A NUL-bearing file renamed with no content change, a second
    NUL-bearing file changed beside it: the rename's section carries no
    ``index`` line, so the blob read is never asked, and both writers keep
    the base's bytes under the text rule — nothing folds and nothing
    raises (the ruling's (P1)(4))."""
    world = tmp_path / "world-rename"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "moved.bin").write_bytes(_blob(6, 3_000))
    (world / "pic.png").write_bytes(_blob(7, 10_240))
    base = _commit_all(world, "the seed")
    _git(world, "mv", "moved.bin", "renamed.bin")
    (world / "pic.png").write_bytes(_blob(8, 10_240))
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"diff --git a/moved.bin b/renamed.bin" in data
    assert b"Binary files a/pic.png and b/pic.png differ" in data
    assert b"\x00" not in data

    root, tree, _tbase, _run = _ready(tmp_path)
    (tree / "moved.bin").write_bytes(_blob(6, 3_000))
    (tree / "pic.png").write_bytes(_blob(7, 10_240))
    _commit_named(tree, "the seed", "moved.bin", "pic.png")
    _git(tree, "mv", "moved.bin", "renamed.bin")
    (tree / "pic.png").write_bytes(_blob(8, 10_240))
    head_t = _commit_named(tree, "the story", "pic.png")

    hand = Path(_write_patch(root, head_t, STORY, git_at=tree)).read_bytes()
    parent_t = _git(tree, "rev-parse", "HEAD~")
    assert hand.split(b"\n", 4)[4] == _readers_bytes(tree, parent_t, head_t) + b"\n"


def test_a_mode_change_alone_beside_a_nul_change_keeps_the_bases_bytes(tmp_path):
    """A mode change alone (chmod +x, no content change), a changed NUL
    file beside it: the mode-only section carries no ``index`` line either
    and the patch is the base's through both writers."""
    world = tmp_path / "world-mode"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "side.txt").write_text("one\ntwo\n", encoding="utf-8")
    (world / "pic.png").write_bytes(_blob(9, 10_240))
    base = _commit_all(world, "the seed")
    (world / "side.txt").chmod(0o755)
    (world / "pic.png").write_bytes(_blob(10, 10_240))
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"old mode 100644\nnew mode 100755" in data
    assert b"Binary files a/pic.png and b/pic.png differ" in data
    assert b"\x00" not in data

    root, tree, _tbase, _run = _ready(tmp_path)
    (tree / "side.txt").write_text("one\ntwo\n", encoding="utf-8")
    (tree / "pic.png").write_bytes(_blob(9, 10_240))
    _commit_named(tree, "the seed", "side.txt", "pic.png")
    (tree / "side.txt").chmod(0o755)
    (tree / "pic.png").write_bytes(_blob(10, 10_240))
    head_t = _commit_named(tree, "the story", "side.txt", "pic.png")

    hand = Path(_write_patch(root, head_t, STORY, git_at=tree)).read_bytes()
    parent_t = _git(tree, "rev-parse", "HEAD~")
    assert hand.split(b"\n", 4)[4] == _readers_bytes(tree, parent_t, head_t) + b"\n"
    assert b"old mode 100644\nnew mode 100755" in hand


def test_a_gitlink_beside_a_nul_change_never_names_an_unheld_id_a_blob(tmp_path):
    """The story moves a subproject whose commit ids the repository does
    not hold (`update-index --cacheinfo 160000`), a changed NUL file
    beside it: the gitlink's section is equal in both readings, so the
    paired branch asks the blob read of no unheld id — the writers keep
    the base's bytes where a consulted ``cat-file`` would raise
    ``fatal: Not a valid object name`` (the ruling's (P1)(4), whose guard
    carries weight now that the catch of the blob read is gone)."""
    world = tmp_path / "world-gitlink"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (world / "pic.png").write_bytes(_blob(9, 10_240))
    _git(world, "add", "a.txt", "pic.png")
    _git(world, "update-index", "--add", "--cacheinfo",
         "160000,3333333333333333333333333333333333333333,sub")
    base = _commit_index(world, "the seed")
    _git(world, "update-index", "--add", "--cacheinfo",
         "160000,4444444444444444444444444444444444444444,sub")
    (world / "pic.png").write_bytes(_blob(10, 10_240))
    _git(world, "add", "pic.png")
    head = _commit_index(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"index 3333333..4444444 160000" in data
    assert b"+Subproject commit 4444444444444444444444444444444444444444" in data
    assert b"\x00" not in data

    root, tree, _tbase, _run = _ready(tmp_path)
    (tree / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    (tree / "pic.png").write_bytes(_blob(9, 10_240))
    _git(tree, "add", "a.txt", "pic.png")
    _git(tree, "update-index", "--add", "--cacheinfo",
         "160000,3333333333333333333333333333333333333333,sub")
    seed_t = _commit_index(tree, "the seed")
    _git(tree, "update-index", "--add", "--cacheinfo",
         "160000,4444444444444444444444444444444444444444,sub")
    (tree / "pic.png").write_bytes(_blob(10, 10_240))
    _git(tree, "add", "pic.png")
    head_t = _commit_index(tree, "the story")

    hand = Path(_write_patch(root, head_t, STORY, git_at=tree)).read_bytes()
    assert hand.split(b"\n", 4)[4] == _readers_bytes(tree, seed_t, head_t) + b"\n"

    mini = tmp_path / "mini-gitlink"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    _git(mini, "add", "a.txt")
    _git(mini, "update-index", "--add", "--cacheinfo",
         "160000,3333333333333333333333333333333333333333,sub")
    root_commit = _commit_index(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert root_patch.split(b"\n", 4)[4] == _roots_body(mini, root_commit) + b"\n"
    assert b"+Subproject commit 3333333333333333333333333333333333333333" in root_patch


def test_a_nul_file_replaced_by_a_symlink_pairs_duplicate_headers(tmp_path):
    """A NUL-bearing file replaced by a symlink of the same name: git's
    own words carry two sections under one ``diff --git a/typ.bin
    b/typ.bin`` header — the deleted file's (``Binary files ... differ``)
    and the new symlink's — and the ``--text`` reading folds the deleted
    file's raw content in their place. The pairing by header lines keeps
    them in order, first to first, and the patch is the base's through
    both writers, no NUL in it: the deleted section once, the symlink's
    own line present. A second world repeats the replacement under a
    committed ``typ.bin diff`` attribute beside a changed NUL pic.png —
    the free excluded sections stand at the place git's own listing gives
    their path, where the counting placement put them after git's own
    remainders and the symlink's line was lost."""
    world = tmp_path / "world-typechange"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "typ.bin").write_bytes(_blob(11, 3_000))
    (world / "pic.png").write_bytes(_blob(12, 10_240))
    base = _commit_all(world, "the seed")
    _git(world, "rm", "-q", "typ.bin")
    (world / "typ.bin").symlink_to("somewhere.typ")
    (world / "pic.png").write_bytes(_blob(13, 10_240))
    head = _commit_all(world, "the story")

    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/typ.bin and /dev/null differ" in data
    assert b"diff --git a/typ.bin b/typ.bin\ndeleted file mode" in data
    assert data.index(b"deleted file mode") < data.index(b"new file mode 120000")
    assert b"\x00" not in data

    root, tree, _tbase, _run = _ready(tmp_path)
    (tree / "typ.bin").write_bytes(_blob(11, 3_000))
    (tree / "pic.png").write_bytes(_blob(12, 10_240))
    _commit_named(tree, "the seed", "typ.bin", "pic.png")
    _git(tree, "rm", "-q", "typ.bin")
    (tree / "typ.bin").symlink_to("somewhere.typ")
    (tree / "pic.png").write_bytes(_blob(13, 10_240))
    head_t = _commit_named(tree, "the story", "typ.bin", "pic.png")

    hand = Path(_write_patch(root, head_t, STORY, git_at=tree)).read_bytes()
    parent_t = _git(tree, "rev-parse", "HEAD~")
    assert hand.split(b"\n", 4)[4] == _readers_bytes(tree, parent_t, head_t) + b"\n"

    mini = tmp_path / "mini-typechange"
    mini.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(mini)], check=True)
    (mini / "typ.bin").symlink_to("somewhere.typ")
    root_commit = _commit_all(mini, "the root")

    root_patch = Path(_write_patch(root, root_commit, STORY, git_at=mini)).read_bytes()
    assert b"+somewhere.typ" in root_patch  # plumbing shows the stored target
    assert b"\x00" not in root_patch

    second = tmp_path / "world-typechange-diffattr"
    second.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(second)], check=True)
    (second / ".gitattributes").write_text("typ.bin diff\n", encoding="utf-8")
    (second / "typ.bin").write_bytes(_blob(14, 3_000))
    (second / "pic.png").write_bytes(_blob(15, 10_240))
    base_s = _commit_all(second, "the seed")
    _git(second, "rm", "-q", "typ.bin")
    (second / "typ.bin").symlink_to("somewhere.typ")
    (second / "pic.png").write_bytes(_blob(16, 10_240))
    head_s = _commit_all(second, "the story")

    data_s = _read(second, base_s, head_s)
    # the base's bytes: git's own words for the range, the writers' one
    # text rule applied — under the `diff` attribute the deleted file's
    # fold carries bytes no UTF-8, whose patch keeps git's carriage
    # returns, the rule's raw branch
    from vsdd.gates.diffpatch import patch_text
    expected_s = patch_text(gitrun.git_bytes(
        second, "diff", "--no-color", "--no-ext-diff", base_s, head_s))
    assert data_s == expected_s
    assert data_s.count(b"deleted file mode") == 1  # the deleted section once
    assert (data_s.index(b"deleted file mode")
            < data_s.index(b"+somewhere.typ"))  # the symlink's own line after

    hand_s = Path(_write_patch(root, head_s, STORY, git_at=second)).read_bytes()
    parent_s = _git(second, "rev-parse", "HEAD~")
    assert (hand_s.split(b"\n", 4)[4]
            == patch_text(gitrun.git_bytes(
                second, "diff", "--no-color", "--no-ext-diff",
                parent_s, head_s)) + b"\n")


def test_a_binary_true_driver_refuses_the_filter_but_not_the_text_rule(
        monkeypatch, tmp_path):
    """A driver whose textconv hides the change and whose
    ``diff.<driver>.binary`` is true: git's own words name the file
    nowhere (the filter's view shows no change), the ``--text`` reading
    carries its true lines, and the file holds no NUL — so the unpaired
    section keeps its ``--text`` words and the further reading is asked
    for no file without a NUL byte: had it been asked, git's answer under
    ``--no-textconv`` would be the one ``Binary files`` line, the true
    lines lost (the 'and only then' of the ruling's (P1)(iii))."""
    world = tmp_path / "world-lowerbin"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    lower = tmp_path / "lower.sh"
    lower.write_text("#!/bin/sh\ntr A-Z a-z <\"$1\"\n", encoding="utf-8")
    lower.chmod(0o755)
    (world / "h.txt").write_text("Apple\nBanana\n", encoding="utf-8")
    (world / "b.txt").write_text("chimp\ndingo\n", encoding="utf-8")
    (world / ".gitattributes").write_text("h.txt diff=lowerbin\n", encoding="utf-8")
    _commit_all(world, "the seed")
    base = _git(world, "rev-parse", "HEAD")
    _git(world, "config", "diff.lowerbin.textconv", str(lower))
    _git(world, "config", "diff.lowerbin.binary", "true")
    (world / "h.txt").write_text("APPLE\nBanana\n", encoding="utf-8")
    (world / "b.txt").write_text("chimp\ndingo\nelephant\n", encoding="utf-8")
    head = _commit_named(world, "the story", "h.txt", "b.txt")

    seen = []
    real = gitrun.git_bytes

    def spy(tree, *args, **kwargs):
        seen.append(args)
        return real(tree, *args, **kwargs)

    monkeypatch.setattr(gitrun, "git_bytes", spy)
    data = _read(world, base, head)
    assert b"+APPLE" in data and b"-Apple" in data
    assert b"+elephant" in data
    assert b"Binary files a/h.txt" not in data
    thirds = [args for args in seen if "--no-textconv" in args
              and "--text" not in args]
    assert thirds == []  # only then: no reading without a NUL-bearing section


def test_a_missing_filtered_answer_raises_not_falls_back(monkeypatch):
    """The further reading answers an unresolved section only where it has
    the section: where it lacks the header too, a fault is raised — the
    readings disagree, and the writer cannot tell what it would write.
    No fallback hands the raw ``--text`` section for a header nothing
    answers (the per-section fallback the ruling's (N1) forbids)."""

    forced = (b"diff --git a/lost.bin b/lost.bin\nindex 3333333..4444444 100644\n"
              b"raw body\x00\n")
    plain = (b"diff --git a/stayed b/stayed\nindex 1111111..2222222 100644\n"
             b"--- a/stayed\n+++ b/stayed\n@@ -1 +1 @@\n-old\n+new\n")

    def dispatched(tree, *args):
        if "--text" in args:
            return forced
        return plain  # the plain and the further reading alike: no lost.bin

    def blobish(oid: str):
        return b"\x00"  # the file holds a NUL: its section is unresolved

    monkeypatch.setattr(gitrun, "git_bytes", dispatched)
    open_child, _opened = _batch_serves(blobish)
    monkeypatch.setattr(gitrun, "cat_file_batch", open_child)
    with pytest.raises(ValueError):
        read_patch("tree",
                   ("diff", "--no-color", "--no-ext-diff", "a", "b"),
                   ("diff", "--no-color", "--no-ext-diff", "--text",
                    "--no-textconv", "a", "b"))


def test_a_plain_section_the_text_read_lacks_stands_last_in_order(monkeypatch):
    """A section git's own words carry that the ``--text`` reading lacks
    stands after the sections the ``--text`` reading carries — kept, in
    git's own order behind them, never dropped and never interleaved
    (planted readings; the shape the plain surplus keeps)."""
    stayed = (b"diff --git a/stayed b/stayed\nindex 1111111..2222222 100644\n"
              b"--- a/stayed\n+++ b/stayed\n@@ -1 +1 @@\n-old\n+new\n")
    surplus = (b"diff --git a/surplus b/surplus\nindex 5555555..6666666 100644\n"
               b"--- a/surplus\n+++ b/surplus\n@@ -1 +1 @@\n-was\n+kept\n")

    def dispatched(tree, *args):
        if args[:2] == ("cat-file", "blob"):
            return b"text"
        if "--text" in args:
            return b"the forced preamble\n" + stayed
        return surplus + stayed

    monkeypatch.setattr(gitrun, "git_bytes", dispatched)
    merged = read_patch("tree",
                        ("diff", "--no-color", "--no-ext-diff", "a", "b"),
                        ("diff", "--no-color", "--no-ext-diff", "--text",
                         "--no-textconv", "a", "b"))
    assert merged == b"the forced preamble\n" + stayed + surplus


def test_the_base_preamble_stands_ahead_of_the_forced_one(monkeypatch):
    """What stands before the first header in the base reading stands
    ahead of the ``--text`` reading's own where the two differ (planted
    readings; git's own diff has no preamble, so this branch has no
    world off the stand-ins — kept measured all the same)."""
    section = (b"diff --git a/f b/f\nindex 1111111..2222222 100644\n"
               b"--- a/f\n+++ b/f\n@@ -1 +1 @@\n-old\n+new\n")

    def dispatched(tree, *args):
        if args[:2] == ("cat-file", "blob"):
            return b"text"
        if "--text" in args:
            return b"a forced preamble\n" + section
        return b"a plain preamble\n" + section

    monkeypatch.setattr(gitrun, "git_bytes", dispatched)
    merged = read_patch("tree",
                        ("diff", "--no-color", "--no-ext-diff", "a", "b"),
                        ("diff", "--no-color", "--no-ext-diff", "--text",
                         "--no-textconv", "a", "b"))
    assert merged == b"a plain preamble\na forced preamble\n" + section


def test_the_blob_read_is_bounded(monkeypatch):
    """ORCH-1678, the blob read's bound: the probe takes the size from the
    stand-in child's header line, reads at most :data:`NUL_PROBE_BYTES`
    bytes of the body — never the whole blob — and ends the child through
    its own handle. A blob a hundred times the bound costs eight thousand
    bytes read, no more."""
    blob = b"\x00" + b"payload\n" * 100_000  # a hundred times the bound
    open_child, opened = _batch_serves(lambda oid: blob)
    monkeypatch.setattr(gitrun, "cat_file_batch", open_child)

    holds = _holds_nul("tree", "abcdef1", {})
    assert holds is True
    assert len(opened) == 1
    assert opened[0].read_total == NUL_PROBE_BYTES


def test_the_text_reading_leaves_the_binary_path_out(monkeypatch, tmp_path):
    """ORCH-1678, the reading's bound: a NUL-bearing file of half a
    megabyte whose section in git's own words is the one ``Binary files``
    line keeps that line in the patch — and its content never crosses the
    pipe: the ``--text`` reading is asked without its path (counted on the
    captured readings), the text neighbour keeps its own lines, and the
    patch is the base's byte for byte."""
    world = tmp_path / "world-wide"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "wide.bin").write_bytes(_blob(21, 512_000))
    (world / "c.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "wide.bin").write_bytes(_blob(22, 512_000))
    (world / "c.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    crossed = []
    real = gitrun.git_bytes

    def counting(tree, *args, **kwargs):
        out = real(tree, *args, **kwargs)
        if "--text" in args:
            crossed.append(len(out))
        return out

    monkeypatch.setattr(gitrun, "git_bytes", counting)
    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/wide.bin and b/wide.bin differ" in data
    assert b"\x00" not in data
    assert b"+three" in data
    # the fold of the half-megabyte file never ran: its content never
    # crossed the pipe, a fraction of its size captured on the way
    assert sum(crossed) < 8 * NUL_PROBE_BYTES


def test_the_added_nul_files_reading_leaves_its_path_out(monkeypatch, tmp_path):
    """ORCH-1678, the added file: a NUL-bearing file the story adds — its
    section carries ``new file mode`` — of half a megabyte beside a text
    change, no attribute anywhere: the patch is the base's byte for byte,
    git's one ``Binary files /dev/null and b/<file> differ`` line in it,
    and the file's content never crosses the pipe — the ``--text`` reading
    is asked without its path, which the section's ``new file mode`` line
    had excluded never (the confirm's measure: a 4 MiB added file's whole
    4,210,856 bytes captured, the same as the base)."""
    world = tmp_path / "world-add-wide"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "new.png").write_bytes(_blob(31, 512_000))
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    crossed = []
    real = gitrun.git_bytes

    def counting(tree, *args, **kwargs):
        out = real(tree, *args, **kwargs)
        if "--text" in args:
            crossed.append(len(out))
        return out

    monkeypatch.setattr(gitrun, "git_bytes", counting)
    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files /dev/null and b/new.png differ" in data
    assert b"\x00" not in data
    assert b"+three" in data
    assert sum(crossed) < 8 * NUL_PROBE_BYTES


def test_the_deleted_nul_files_reading_leaves_its_path_out(monkeypatch, tmp_path):
    """ORCH-1678, the deleted file: a NUL-bearing file the story deletes —
    its section carries ``deleted file mode`` — of half a megabyte beside
    a text change, no attribute anywhere: the patch is the base's byte for
    byte, git's one ``Binary files a/<file> and /dev/null differ`` line in
    it, and the file's content never crosses the pipe (the confirm's
    measure: a 4 MiB deleted file's whole 4,210,946 bytes captured, the
    same as the base)."""
    world = tmp_path / "world-del-wide"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "logo.png").write_bytes(_blob(33, 512_000))
    (world / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
    base = _commit_all(world, "the seed")
    (world / "logo.png").unlink()
    (world / "a.txt").write_text("one\ntwo\nthree\n", encoding="utf-8")
    head = _commit_all(world, "the story")

    crossed = []
    real = gitrun.git_bytes

    def counting(tree, *args, **kwargs):
        out = real(tree, *args, **kwargs)
        if "--text" in args:
            crossed.append(len(out))
        return out

    monkeypatch.setattr(gitrun, "git_bytes", counting)
    data = _read(world, base, head)
    assert data == _readers_bytes(world, base, head)
    assert b"Binary files a/logo.png and /dev/null differ" in data
    assert b"\x00" not in data
    assert b"+three" in data
    assert sum(crossed) < 8 * NUL_PROBE_BYTES


def test_the_hand_writers_root_branch_leaves_the_added_path_out(
        monkeypatch, tmp_path):
    """ORCH-1678, the hand writer's ``diff-tree --root`` branch: a
    parentless commit whose tree adds a half-megabyte NUL-bearing file
    beside a text file — the branch knows only added files, every section
    of it carrying ``new file mode`` — and the file's content never
    crosses the pipe, where the ``new file mode`` line had the section
    excluded never and the fold crossed the whole body. The commit has no
    parent — a fresh ``git init`` world, as the mini worlds below have
    theirs — so ``_write_patch`` takes its ``diff-tree --root`` branch,
    whose ``--text`` call the counting stand-in names: it begins with
    ``diff-tree`` and ``--root`` (T5), where a stand-in on the tree
    ``_ready`` makes had left the branch to its parent half alone."""
    root, _tree, _tbase, _run = _ready(tmp_path)
    world = tmp_path / "world-root-branch"
    world.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(world)], check=True)
    (world / "wide.bin").write_bytes(_blob(32, 512_000))
    (world / "c.txt").write_text("one\ntwo\n", encoding="utf-8")

    crossed = []
    beginnings = []
    real = gitrun.git_bytes

    def counting(where, *args, **kwargs):
        out = real(where, *args, **kwargs)
        if "--text" in args:
            crossed.append(len(out))
            beginnings.append(tuple(args[:2]))
        return out

    monkeypatch.setattr(gitrun, "git_bytes", counting)
    root_commit = _commit_all(world, "the root commit")
    data = Path(_write_patch(root, root_commit, STORY,
                             git_at=world)).read_bytes()
    want = _roots_body(world, root_commit)
    # the hand writer's file carries the four head lines before the diff
    assert data.split(b"\n", 4)[4] == want + b"\n"
    assert b"Binary files /dev/null and b/wide.bin differ" in data
    assert b"\x00" not in data
    assert sum(crossed) < 8 * NUL_PROBE_BYTES
    assert beginnings, "the --text reading was asked"
    assert beginnings[0][:2] == ("diff-tree", "--root")
