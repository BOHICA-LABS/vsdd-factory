"""The byte law of the eighth round's readers, without a git process: the
``commondir`` read only in the form git writes and the ``packed-refs`` read
whole, in the form git writes it (the findings
widen-rules-order-r7-C1-2, widen-rules-order-r5-C1-1)."""

from __future__ import annotations

from pathlib import Path

from vsdd.hooks import gitfs

_ID = b"a" * 40 + b"\n"


def _candidate(tmp_path: Path, commondir: bytes | None) -> Path:
    """A git-directory candidate — named ``.git``, so ``tmp_path`` is its
    worktree root for :func:`gitfs.head_sha` — with ``objects/``, ``refs/``,
    a ``HEAD`` of the form git writes and, when given, a ``commondir`` of
    drawn bytes."""
    dot = tmp_path / ".git"
    (dot / "objects").mkdir(parents=True, exist_ok=True)
    (dot / "refs" / "heads").mkdir(parents=True, exist_ok=True)
    (dot / "HEAD").write_bytes(b"ref: refs/heads/topic\n")
    if commondir is not None:
        (dot / "commondir").write_bytes(commondir)
    return dot


def test_commondir_forms_the_reader_takes(tmp_path):
    """The one form git writes — ``../..`` and one newline, or an absolute
    path and one newline — names a common directory; every neighbouring
    shape is unreadable, the candidate is *taken* for a git directory all
    the same — :func:`gitfs.worktree_root` stops there, for the ruling asks
    for ``head_name`` ``None`` judged guarded, not for the candidate walked
    past — and the branch read answers ``None``."""
    assert gitfs._read_common_dir(_candidate(tmp_path, None)) == (True, None)

    plain = _candidate(tmp_path, b"../..\n")
    assert gitfs._read_common_dir(plain) == (True, "../..")
    assert gitfs.is_git_directory(plain) is False  # ../.. holds no objects

    absolute = _candidate(tmp_path, b"/absent/place\n")
    assert gitfs._read_common_dir(absolute) == (True, "/absent/place")
    assert gitfs.is_git_directory(absolute) is False

    # a relative climb other than ../.. is not a form git writes: unreadable
    # even where it would resolve, the candidate taken and the branch judged
    # guarded by the ruling
    common = tmp_path / "common"
    (common / "objects").mkdir(parents=True, exist_ok=True)
    (common / "refs" / "heads").mkdir(parents=True, exist_ok=True)
    pointing = _candidate(tmp_path, b"../common\n")
    assert gitfs._read_common_dir(pointing) == (False, None)
    assert gitfs.is_git_directory(pointing) is True
    assert gitfs.head_name(pointing) is None


def test_commondir_forms_the_reader_refuses(tmp_path):
    """Empty, newline-less, two-line, carriage-return-tailed, spaced and
    clipped ``commondir`` bytes are not a form git writes: unreadable, the
    candidate taken for a git directory, and the branch, its store and its
    id all unanswered — fail-closed, a guarded branch."""
    rows = (
        b"",
        b"\n",
        b"../..",
        b"../..\n\n",
        b" ../..\n",
        b"../..\n \n",
        b"../../.git \n",
        b"../../.git\t\n",
        b"../../.git\x0b\n",
        b"./../..\n",
        b"../.. \n",
        b"../..\r\n",
        b"/abs\n/x\n",
        b"/abs\r\n",
    )
    for data in rows:
        dot = _candidate(tmp_path, data)
        assert gitfs._read_common_dir(dot) == (False, None), (data,)
        assert gitfs.is_git_directory(dot) is True, (data,)
        assert gitfs.head_name(dot) is None, (data,)
        assert gitfs.head_sha(dot) is None, (data,)


def test_an_absolute_commondir_with_multibyte_name(tmp_path):
    """An absolute ``commondir`` carries any bytes a path may hold — the
    file is read as bytes, decoded with ``os.fsdecode`` — and the named
    directory, not the file's decodability, decides the verdict; the ref
    store follows the name, and a branch whose loose file lies there is
    read."""
    name = "sto re字"
    common = tmp_path / name
    (common / "objects").mkdir(parents=True)
    (common / "refs" / "heads").mkdir(parents=True)

    dot = _candidate(tmp_path, str(common).encode("utf-8") + b"\n")
    ok, text = gitfs._read_common_dir(dot)
    assert ok and text == str(common)
    assert Path(text) == common
    assert gitfs.is_git_directory(dot) is True

    (common / "refs" / "heads" / "topic").write_bytes(_ID)
    assert gitfs.head_name(dot) == ("branch", "topic")
    assert gitfs.head_sha(dot) == "a" * 40
