"""Git facts for the runner (plan 3.6; hooks.md 2.4).

Budgets: a rule may start at most one ``git`` subprocess, with a 1.5 s
timeout, and no rule makes a network call. Git facts that can be read from
files — ``HEAD``, worktree pointers, packed refs — are read from files here;
:data:`git` is the one subprocess helper, for the facts that need a process.
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

from .. import project as _project

if TYPE_CHECKING:  # pragma: no cover - typing only
    from .model import Ctx

__all__ = [
    "worktree_root",
    "branch",
    "head_sha",
    "git",
    "git_dir",
    "pointer_dir",
    "is_git_directory",
    "read_head",
    "head_name",
]

GIT_TIMEOUT_SECONDS = 1.5


def worktree_root(path: str | Path) -> Path | None:
    """The nearest directory (upwards) that holds a ``.git`` naming a git
    directory — a ``.git`` directory that fails git's own test is walked
    past, as git's ``setup_git_directory`` goes on upwards (the finding
    widen-rules-order-r4-C2-3), and a ``.git`` pointer file that is not in
    the form git writes stops the walk, for the place is a git place whose
    branch is judged guarded, never an outer worktree's branch with it (the
    finding fix-git-forms-C1-2). The questions are ``os.path`` ones, not
    pathlib predicates: a word of a tool call can carry a component past the
    file-name limit, which pathlib's predicates raise on under Python 3.11
    to 3.13 where ``os.path`` answers ``False`` (finding
    ci-longname-C1-2)."""
    current = Path(os.path.abspath(path))
    if os.path.isfile(current):
        current = current.parent
    while True:
        if os.path.exists(current / ".git") and git_dir(current) is not None:
            return current
        parent = current.parent
        if parent == current:
            return None
        current = parent


def branch(path: str | Path) -> str | None:
    """The checked-out branch of the worktree that holds ``path``; the commit
    SHA when detached (the project reader's own resolution)."""
    root = worktree_root(path)
    if root is None:
        return None
    return _project.read_branch(root)


def head_sha(path: str | Path) -> str | None:
    """The commit ``HEAD`` names, read from files through the one reader of
    the name (:func:`_head_name_and_loose_id`, :func:`head_name`'s law,
    which answers only the forms git itself writes): a branch resolves
    through its loose ref, then a packed ref, in the one ref store the
    name's reading used and hands back with it (:func:`_ref_store` reads
    the ``commondir`` once, so the store's refusal is reached wherever the
    reading reached it — the finding fix-git-forms-C2-4) — the common
    directory, where git reads a branch's ref, never a linked worktree's
    own directory, so a story worktree on a branch resolves too, the case
    the story runner works in;
    the loose ref's id comes from the same single reading of the file the
    name's verdict made, and no ref file is opened twice (the finding
    fix-git-forms-C1-4); a detached id is returned as the reader read it; an
    unreadable ``HEAD`` names no commit, and an unborn branch none. Only the
    errors of absence say a ref file is not there; any other OSError answers
    ``None`` (the finding widen-rules-order-r5-C1-1). A packed line is taken
    only as exactly 40 or 64 lower-case hexadecimal digits, one space and
    the full ref name, in a file wholly in the form git writes — anything
    else in the place of an id answers ``None``, never the file's own text
    (the finding widen-rules-order-r5-C1-1)."""
    root = worktree_root(path)
    if root is None:
        return None
    resolved = git_dir(root)
    if resolved is None:
        return None
    reading = _head_name_and_loose_id(resolved)
    if reading is None:
        return None
    kind, value, oid, store = reading
    if kind == "detached":
        return value
    if oid is not None:
        return oid  # the loose ref's id, from the one reading
    ref = "refs/heads/" + value
    return _packed_id(store, ref.encode("utf-8", "surrogateescape"))


#: The one header line git writes into a ``packed-refs``, measured at the
#: installed git, 2.50.1, over ``git pack-refs --all`` — one trailing space
#: behind ``sorted``, with the newline cut in the reader.
_PACKED_HEADER = b"# pack-refs with: peeled fully-peeled sorted "


def _write_packed_refs(records: list[tuple[bytes, bytes, bytes | None]]) -> bytes | None:
    """The ``packed-refs`` the records make in the one form git writes
    (measured at the installed git, 2.50.1, over ``git pack-refs --all`` and
    over ``git clone``): the header :data:`_PACKED_HEADER`, then every record
    as ``<id> <name>`` and one newline, the names in git's strictly ascending
    order and no name twice, and, when a record carries one, a peeled line
    ``^<id>`` directly behind it — whatever the record's ref name is, for git
    peels any record whose object is an annotated tag, not only a
    ``refs/tags`` record (the finding fix-git-forms-C2-2). Every rule of the
    form is carried here, so the parsers only split and the comparison is the
    sole refusal: a record id and a peel id are exactly 40 or 64 lower-case
    hexadecimal digits, of one width through the whole file — one object
    format per repository, so one per file — a name is one :func:`_refname_ok`
    takes, and the names ascend strictly. A name :func:`_refname_ok` refuses,
    names out of git's ascending order, an id or peel id of another shape, or
    a width mixed with another is not writable in the one form: ``None``
    (the finding fix-git-forms-C2-1)."""
    out = _PACKED_HEADER + b"\n"
    seen: bytes | None = None
    width = 0
    for name, oid, peel in records:
        checked = _id_of_body(oid)
        if checked is None:
            return None
        if not width:
            width = len(oid)
        elif len(oid) != width:
            return None
        if peel is not None and (
            _id_of_body(peel) is None or len(peel) != width
        ):
            return None
        if not _refname_ok(name) or (seen is not None and not name > seen):
            return None
        seen = name
        out += oid + b" " + name + b"\n"
        if peel is not None:
            out += b"^" + peel + b"\n"
    return out


def _packed_refs_form(packed: bytes) -> list[tuple[bytes, bytes, bytes | None]] | None:
    """The records ``packed`` holds when the whole file is in the form git
    writes, read by the round trip itself (the ruling on the finding
    fix-git-forms-C2-1): the file split on a newline only and read only when
    it ends with one — an unterminated last line is a file git dies over
    ('unterminated line in .git/packed-refs') and answers no id, and
    ``bytes.splitlines`` would also break at a lone carriage return, where a
    line's tail would ride into the ref's name; a first line that begins
    with ``#`` is skipped as the header's, and every other line is a record
    or the peel of the record behind it — the parse only splits, for every
    rule of the form is carried by :func:`_write_packed_refs`: ids, one
    width per file, refnames, the ascending order, the header exact — and
    the whole read written back equal to the bytes it was read from is the
    one refusal. A line behind no record cannot be written back under a
    record, and is refused before the write; git dies 'unexpected line in
    .git/packed-refs' over a malformed record, and the reader refuses the
    file instead of skipping one. Any other shape answers ``None``, never
    its first field unchecked (the finding widen-rules-order-r5-C1-1).
    Records as ``(name, id, peel)`` triples, the peel ``None`` where the
    record carries no peeled line."""
    lines = packed[:-1].split(b"\n")
    at = 0
    if lines and lines[0].startswith(b"#"):
        at = 1
    records: list[tuple[bytes, bytes, bytes | None]] = []
    for line in lines[at:]:
        if line.startswith(b"^"):
            if not records:
                return None  # a peel with no record behind it: unwritable
            records[-1] = (records[-1][0], records[-1][1], line[1:])
            continue
        head, _space, name = line.partition(b" ")
        records.append((name, head, None))
    written = _write_packed_refs(records)
    if written is None or written != packed:
        return None
    return records


def _packed_id(store: Path, ref: bytes) -> str | None:
    """The id the ``packed-refs`` of ``store`` holds for ``ref``, read only
    when the whole file is in the form git writes
    (:func:`_packed_refs_form`, the round trip of the ruling on the finding
    fix-git-forms-C2-1): records of one id of exactly 40 or 64 lower-case
    hexadecimal digits, one space and the full ref name, the names strictly
    ascending so no name is written twice — git answers a duplicated name by
    whichever duplicate its binary search lands on, its own reading and not
    the file's order, so the reader refuses the file instead of choosing
    (the finding fix-git-forms-C2-4) — and a peeled ``^<id>`` line directly
    behind the record it peels, whatever that record's ref name is. Any
    other shape answers ``None``, never its first field unchecked (the
    finding widen-rules-order-r5-C1-1), and so does a packed file that
    cannot be read. ``None`` when the file is absent: an unborn branch."""
    try:
        packed = (store / "packed-refs").read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return None
    records = _packed_refs_form(packed)
    if records is None:
        return None
    answer = None
    for name, oid, _peel in records:
        if name == ref:
            answer = oid.decode("ascii")
    return answer


#: The one relative spelling git writes into a ``commondir``: a linked
#: worktree's administrative directory sits two levels under the common one,
#: ``.git/worktrees/<name>``, and the file reads ``../..`` and one newline —
#: measured at the installed git, 2.50.1, over ``git worktree add`` with and
#: without ``worktree.useRelativePaths``, over drawn worktree names, a moved
#: worktree and a repaired one, which rewrite the ``.git`` pointer file and
#: never this file. Beside it git writes an absolute path and one newline,
#: and nothing else (the ruling on the finding widen-rules-order-r7-C1-2).
_COMMON_RELATIVE = b"../.."


def _write_common_dir(body: bytes) -> bytes | None:
    """The one form git writes a ``commondir`` in: one line of ``../..`` or
    of an absolute path and one terminating newline (measured at the
    installed git, 2.50.1, over ``git worktree add`` with and without
    ``worktree.useRelativePaths``, over drawn worktree names, a moved
    worktree and a repaired one, which rewrite the ``.git`` pointer file and
    never this file). An empty body, a second line, a body that is neither
    the climb nor an absolute path, and a NUL — no pathname of a directory
    git writes carries one — are not writable in the one form: ``None``
    (the finding fix-git-forms-C2-1)."""
    if not body or b"\n" in body or b"\x00" in body:
        return None
    if body != _COMMON_RELATIVE and not body.startswith(b"/"):
        return None
    return body + b"\n"


def _read_common_dir(path: Path) -> tuple[bool, str | None]:
    """The common directory a ``commondir`` file names, read by the round
    trip itself (the ruling on the finding fix-git-forms-C2-1, over the one
    form git writes of the finding widen-rules-order-r7-C1-2): the tail is
    read the way git reads it — one trailing newline and then one trailing
    carriage return trimmed — and the file is answered only when the answer
    written back in the one form git writes (:func:`_write_common_dir`)
    equals the bytes it was read from. A ``commondir`` in another shape —
    empty, without the newline, of two lines, with a trailing space, a body
    still ending in a carriage return (git trims one trailing newline and
    then one carriage return, so git never writes one), another relative
    climb — is not a form git writes and is *unreadable*: ``(False,
    None)``, which every caller judges fail-closed, a guarded branch or no
    git directory, exactly as the ruling on the finding
    widen-rules-order-r5-C1-1 judges an unreadable ``HEAD``. ``(True,
    text)`` — the file names ``text``; ``(True, None)`` — it is absent, this
    git directory is its own common store; ``(False, None)`` — it exists and
    cannot be read, or is not in the form git writes. As bytes, decoded with
    ``os.fsdecode``, which accepts any byte string — a ``commondir`` no
    UTF-8 decoder takes made :func:`head_name` raise
    ``UnicodeDecodeError`` through :func:`_loose_ref_is_id` before (the
    finding widen-rules-order-r7-C1-2)."""
    try:
        data = (path / "commondir").read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return True, None
    except OSError:
        return False, None
    tail = data[:-1] if data.endswith(b"\n") else data
    if tail.endswith(b"\r"):
        # git trims one trailing newline and then one trailing carriage
        # return, so a body still ending in \r is not a form git writes
        tail = tail[:-1]
    written = _write_common_dir(tail)
    if written is None or written != data:
        return False, None
    return True, os.fsdecode(tail)


def _ref_store(git_dir: Path) -> Path | None:
    """The one directory the loose refs and ``packed-refs`` of the shared
    branch namespace are read from, as git reads them (refs/files-backend.c
    ``files_ref_path``, ``REF_TYPE_NORMAL``): the common directory when a
    ``commondir`` file names one, the git directory itself otherwise —
    never a linked worktree's own directory, where a private
    ``refs/heads/<branch>`` or a private ``packed-refs`` would speak for a
    branch git does not read (the finding widen-rules-order-r5-C1-1).
    ``None`` when the ``commondir`` exists but cannot be read, or is not in
    the form git writes: the store is unknown, and the callers answer
    unreadable. The joined path is never spelled over: the ``..`` of the
    relative form is resolved by the kernel at the open, as git's own read
    of the files is, and not collapsed lexically, which would take a path
    through a link for the path it points at."""
    ok, text = _read_common_dir(git_dir)
    if not ok:
        return None
    if text is None:
        return git_dir
    target = Path(text)
    if not target.is_absolute():
        target = git_dir / target
    return target


#: The one spelling git writes into a ``.git`` pointer file (``setup.c``'s
#: ``read_gitfile_gently`` measured at the installed git, 2.50.1): the exact
#: prefix ``gitdir: `` — one space — then the path, then one newline. git
#: trims only a trailing newline and then a trailing carriage return and
#: takes what stands between as the path, spaces included; the ruling on the
#: finding fix-git-forms-C1-2 reads the file at the level of bytes and only
#: in this form.
_GITFILE_PREFIX = b"gitdir: "


def _write_gitfile(target: bytes) -> bytes | None:
    """The one form git writes a ``.git`` pointer file in (``setup.c``'s
    ``read_gitfile_gently`` measured at the installed git, 2.50.1): the exact
    prefix ``gitdir: `` — one space — then the path, then one newline. An
    empty path and a path carrying a newline, a carriage return or a NUL —
    git reads the pointer cut at the NUL and refuses the cut place ('not a
    git repository', measured), a file git never writes — are not writable
    in the one form: ``None`` (the finding fix-git-forms-C2-1)."""
    if not target or b"\n" in target or b"\r" in target or b"\x00" in target:
        return None
    return _GITFILE_PREFIX + target + b"\n"


def gitfile_target(data: bytes) -> bytes | None:
    """The pointer path ``data`` carries when the file is in the one form git
    writes, read by the round trip itself (the ruling on the finding
    fix-git-forms-C2-1): the tail is read the way git reads it — one trailing
    newline and then one trailing carriage return trimmed — and the file is
    answered only when the answer written back in the one form git writes
    (:func:`_write_gitfile`) equals the bytes it was read from. The path
    keeps every other byte it carries — a trailing space is the path's own,
    the case the finding fix-git-forms-C1-2 measures — and ``None`` is
    returned for any other content: unreadable, judged fail-closed by the
    caller. The writer's prefix is carried in no hand check of its own: a
    file without the exact ``gitdir: `` prefix is written back from the cut
    tail and the comparison refuses it, never a second rule."""
    target = data[len(_GITFILE_PREFIX) :]
    if target.endswith(b"\n"):
        target = target[:-1]
    if target.endswith(b"\r"):
        target = target[:-1]
    written = _write_gitfile(target)
    if written is None or written != data:
        return None
    return target


# The reader's first, private name, kept as an alias:
# tests/hooks/test_git_forms_roundtrip.py reads it there
# (fix-worktree-own-pointer-C2-3).
_gitfile_target = gitfile_target


def pointer_dir(root: Path) -> Path | None:
    """The pointer half of :func:`git_dir`: the ``.git`` directory itself, or
    the ``gitdir:`` target of the ``.git`` file joined to ``root`` when it is
    relative (git >= 2.48's ``worktree.useRelativePaths``) and normalised.
    The pointer file is read at the level of bytes, and only in the form git
    writes — ``gitdir: `` + path + one newline, the writer
    (:func:`_write_gitfile`) carrying the form and the comparison of the
    round trip (:func:`gitfile_target`) being the one refusal (the finding
    fix-git-forms-C2-1). A place with no ``.git``, and a pointer not in that
    form, answer ``None``. git's own test of the candidate is *not* applied
    here: the project readers of a branch — :func:`project.read_branch` and
    :func:`project.main_checkout` — read through this half without it, so a
    ``.git`` of their making whose
    ``objects/`` or ``refs/`` git's own test would ask after is read from its
    files still, and the test stays with :func:`git_dir` (the finding
    fix-git-forms-r2-C1-1). An ``OSError`` of the file's own reading is
    raised to the caller, for the readers answer ``None`` over it and
    :func:`git_dir` walks the place past, as it does the absence."""
    dot_git = root / ".git"
    if dot_git.is_file():
        target = _gitfile_target(dot_git.read_bytes())
        if target is None:
            return None
        gitdir = Path(os.fsdecode(target))
        candidate = gitdir if gitdir.is_absolute() else root / gitdir
        return Path(os.path.normpath(candidate))
    if dot_git.is_dir():
        return dot_git
    return None


def git_dir(root: Path) -> Path | None:
    """The git directory behind a checkout or linked worktree: the ``.git``
    directory itself, or the ``gitdir:`` target of the ``.git`` file joined to
    ``root`` when it is relative (git >= 2.48's ``worktree.useRelativePaths``),
    through the one pointer reading :func:`pointer_dir`. A pointer not in the
    form git writes is *unreadable*: the place is a git place —
    :func:`worktree_root` stops at it, so the place's own branch is judged
    and no outer worktree's branch with it — and the pointer file's own path
    is returned, the one nameable directory, under which every reading of a
    ``HEAD`` answers unreadable and merge-guard judges a guarded branch;
    ``None`` never leaves the caller guessing an outer place's branch. A
    candidate in the written form is returned only when it passes
    :func:`is_git_directory` — git's own test of one (the finding
    widen-rules-order-r4-C2-1) — and ``None`` otherwise. The same answer
    carries a candidate whose test raises — the ``ValueError`` of a path with
    an embedded NUL among them, which git reads cut at the NUL and refuses
    (a fatal error at exit 128; the wording varies with git's version): the
    exception names no git directory, and the
    place is judged guarded rather than riding the exception out to the
    runner (the finding fix-git-forms-C2-1)."""
    dot_git = root / ".git"
    try:
        candidate = pointer_dir(root)
    except OSError:
        return None
    if candidate is None:
        return dot_git if dot_git.is_file() else None
    try:
        return candidate if is_git_directory(candidate) else None
    except (OSError, ValueError):
        return dot_git if dot_git.is_file() else None


_HEXDIGITS = frozenset(b"0123456789abcdefABCDEF")

#: The whitespace git's readers skip after ``ref:`` and trim off the tail:
#: space, tab, newline and carriage return, and nothing else.
#: ``validate_headref`` tests each byte against these four and the ref reader
#: of ``refs/files-backend.c`` trims exactly these four off the tail; Python's
#: ``str.lstrip``, ``str.strip`` and ``\\s`` would also skip ``\\x0b``,
#: ``\\x1c`` and U+00A0, which git does not, and a ``HEAD`` of
#: ``ref:\\x0brefs/heads/topic`` would name a branch git's own discovery walks
#: past (the finding widen-rules-order-r5-C1-1). The measured corollary at
#: git 2.50.1: a trailing ``\\x0b`` or ``\\x0c`` is *not* trimmed from a ref
#: name — ``ref: refs/heads/topic\\x0b\\n`` leaves the name
#: ``refs/heads/topic\\x0b``, which resolves to nothing.
_HEAD_WS = frozenset(b" \t\n\r")

#: The width of the read for the verdict: git's ``validate_headref`` reads
#: ``HEAD`` into a buffer of 256 and one byte is the terminator, so a ``ref:``
#: pushed past 255 bytes by whitespace is not a ``HEAD`` git's discovery
#: accepts — the measured behaviour of the installed git (2.50.1), which
#: walks past such a directory (the finding widen-rules-order-r6-C1-1). The
#: window is the verdict's only; the ref *name* is read from the whole file
#: by :func:`head_name`, for the forms git itself writes.
_HEAD_READ_LIMIT = 255


def read_head(head: Path) -> tuple[str, str] | None:
    """The one reader of a ``HEAD``'s *verdict*, at the level of bytes,
    ported from git 2.50.1's ``setup.c`` ``validate_headref`` — the reading
    that decides for ``setup_git_directory`` whether a candidate is a git
    directory (the findings widen-rules-order-r5-C1-1,
    widen-rules-order-r6-C1-1). Returns what the bytes say:
    ``("symref", ref)`` — the file reads ``ref:`` then a ref under ``refs/``;
    ``("link", ref)`` — a symlink whose target starts with ``refs/``
    (``core.preferSymlinkRefs``); ``("oid", hex)`` — a detached commit id;
    ``None`` — not a ``HEAD`` git's discovery accepts. The branches of the
    port, each the verdict git's own makes:
    - no path, or a path that is neither symlink nor regular file (a
      directory, a fifo): invalid;
    - a symlink: valid when the target's first bytes are ``refs/``; the file
      at the target is never read;
    - a regular file: the first 255 bytes are read (git's buffer of 256 less
      its terminator);
    - content beginning ``ref:``: after the prefix the bytes may skip only
      space, tab, newline and carriage return (:data:`_HEAD_WS`), then
      ``refs/`` must follow — whatever bytes stand behind ``refs/``, valid
      bytes, NULs or bytes above 127, the verdict takes (git reads them as
      bytes and never decodes them); the returned name is a convenience for
      callers that do not need git's whole-file reading —
      :func:`head_name` reads the name;
    - otherwise the content is a detached id when its first 64, or its first
      40, bytes are all hexadecimal digits (git's ``get_oid_hex_any`` reads a
      fixed width and checks nothing after it — ``<sha>trailing`` and
      ``<sha>a`` are accepted; `` <sha>`` and a leading newline are not, the
      id must start at the file's first byte); the value is the id, 64
      digits when the first 64 are hexadecimal, 40 otherwise, lower-case as
      git prints it;
    - the bytes are never decoded into text for the verdict: a verdict
      reached on UTF-8-ness of the bytes behind ``refs/`` would walk past
      directories git takes — ``ref: refs/heads/t\\xffpic`` is a git
      directory for git and here alike.
    The verdict's consumer is :func:`is_git_directory`; the consumers of the
    *name* — :func:`head_sha` and :func:`project.read_branch` — take it from
    :func:`head_name` instead, which answers only the forms git itself
    writes. No ``str.strip``, ``str.split`` or ``\\s`` of Python
    stands between the bytes and the verdict."""
    try:
        mode = os.lstat(head).st_mode
    except OSError:
        return None
    if stat.S_ISLNK(mode):
        try:
            target = os.readlink(head)
        except OSError:
            return None
        return ("link", target) if target.startswith("refs/") else None
    if not stat.S_ISREG(mode):
        return None
    try:
        with open(head, "rb") as handle:
            data = handle.read(_HEAD_READ_LIMIT)
    except OSError:
        return None
    if data.startswith(b"ref:"):
        rest = data[len("ref:") :]
        at = 0
        while at < len(rest) and rest[at] in _HEAD_WS:
            at += 1
        rest = rest[at:]
        if not rest.startswith(b"refs/"):
            return None
        return "symref", rest.rstrip(b" \t\n\r").decode(
            "utf-8", errors="surrogateescape"
        )
    if len(data) >= 64 and all(byte in _HEXDIGITS for byte in data[:64]):
        return "oid", data[:64].decode("ascii").lower()
    if len(data) >= 40 and all(byte in _HEXDIGITS for byte in data[:40]):
        return "oid", data[:40].decode("ascii").lower()
    return None


#: The lower-case hexadecimal digits of an object id, as git writes them.
_OCTETS = frozenset(b"0123456789abcdef")

#: The one symref spelling git writes to ``HEAD``: its exact prefix, one
#: space after the colon (measured at the installed git, 2.50.1: ``git init
#: -b <name>``, a checkout, a switch and a linked worktree each write
#: ``ref: refs/heads/<name>`` and one newline).
_SYMREF_FORM = b"ref: refs/heads/"

#: The bytes of git's ``check_refname_component`` (``refs.c`` of the
#: installed git, 2.50.1, measured over that git's refusals) refused inside
#: one refname component beyond the control bytes, DEL and the space:
#: tilde, circumflex, colon, question mark, asterisk, the opening bracket
#: and the backslash. The closing bracket is *not* refused: git's
#: ``refname_disposition`` takes 0x5d as an ordinary byte, ``git
#: check-ref-format --branch`` accepts ``a]b``, and a checkout writes
#: ``ref: refs/heads/a]b`` (the finding widen-rules-order-r7-C1-1).
_BAD_COMPONENT_BYTES = frozenset(b"~^:?*[\\")


def _id_of_body(body: bytes) -> str | None:
    """The object id ``body`` holds when it is exactly 40 or 64 lower-case
    hexadecimal digits, as ``str``; ``None`` otherwise."""
    if len(body) in (40, 64) and all(byte in _OCTETS for byte in body):
        return body.decode("ascii")
    return None


def _refname_ok(refname: bytes) -> bool:
    """git's own check of a ref name, ``check_refname_format`` with no flag
    (``refs.c`` of the installed git, 2.50.1), on the name's bytes, each
    refusal measured at that git: a control byte (below 0x20), DEL (0x7f),
    a space, one of ``~ ^ : ? * [`` and the backslash, a ``..``, a ``@{``,
    a component that begins with a dot or ends with ``.lock``, an empty
    component (a doubled slash), and a name that ends with a dot or a slash
    — a trailing slash leaves a component of zero length. The port of the
    rules a name is *written* under, not of the reading of a ref file: the
    ruling on the finding widen-rules-order-r5-C1-1 answers a name only for
    the forms git itself writes."""
    if not refname or refname.endswith(b"."):
        return False  # an empty name; the name ends with a dot
    start = 0
    while True:
        end = refname.find(b"/", start)
        if end < 0:
            end = len(refname)
        if end == start:
            return False  # an empty component: a doubled or trailing slash
        component = refname[start:end]
        if component[0] == 0x2E:
            return False  # a component that begins with a dot
        if component.endswith(b".lock"):
            return False
        last = 0
        for byte in component:
            if byte < 0x20 or byte == 0x7F:
                return False  # a control byte, DEL
            if byte == 0x20 or byte in _BAD_COMPONENT_BYTES:
                return False  # a space, or one of ~ ^ : ? * [ and the backslash
            if last == 0x2E and byte == 0x2E:
                return False  # ..
            if last == 0x40 and byte == 0x7B:
                return False  # @{
            last = byte
        if end == len(refname):
            return True
        start = end + 1


def _write_head_symref(refname: bytes) -> bytes | None:
    """The one symref form git writes to ``HEAD`` (measured at the installed
    git, 2.50.1: ``git init -b <name>``, a checkout, a switch and a linked
    worktree each write ``ref: refs/heads/<name>`` and one newline): the
    exact prefix ``ref: `` — one space — then the ref name, then one newline.
    A target outside ``refs/heads/`` and a name :func:`_refname_ok` refuses
    are not writable in the one form: ``None``."""
    if not refname.startswith(b"refs/heads/") or not _refname_ok(refname):
        return None
    return b"ref: " + refname + b"\n"


def _write_head_oid(oid: bytes) -> bytes | None:
    """The one detached form git writes to ``HEAD``: exactly 40 or 64
    lower-case hexadecimal digits — git prints an id lower-cased — and one
    newline. Anything else is not writable in the one form: ``None``."""
    if len(oid) not in (40, 64) or not all(byte in _OCTETS for byte in oid):
        return None
    return oid + b"\n"


def _head_name_and_loose_id(
    git_directory: Path,
) -> tuple[str, str, str | None, Path] | None:
    """The one reading of ``HEAD`` and of the loose ref its branch names:
    :func:`head_name`'s law, with the loose ref's id handed back from that
    reading, so :func:`head_sha` never opens the ref a second time (the
    finding fix-git-forms-C1-4), and with the one ref store the reading used
    handed back with them, so :func:`head_sha` never reads the
    ``commondir`` a second time, where its ``store is None`` refusal would
    be reached only by a race (the finding fix-git-forms-C2-4). The bytes
    are read by the round trip itself (the ruling on the finding
    fix-git-forms-C2-1): the tail is read the way git reads it — one
    trailing newline and then one trailing carriage return trimmed, and, for
    a symref, the whitespace behind ``ref:`` skipped, git's own reading —
    and the file is answered only when the reading written back in the one
    form git writes (:func:`_write_head_symref`, :func:`_write_head_oid`)
    equals the bytes it was read from; anything else is unreadable, by
    exactly :func:`head_name`'s law. ``("branch", name, id, store)`` — the
    branch's loose file is there and holds the id; ``("branch", name, None,
    store)`` — the branch is packed or unborn; ``("detached", id, None,
    store)``; ``None`` — unreadable."""
    store = _ref_store(Path(git_directory))
    if store is None:
        return None  # a commondir that cannot be read: the store is unknown
    head = Path(git_directory) / "HEAD"
    try:
        mode = os.lstat(head).st_mode
    except OSError:
        return None
    if not stat.S_ISREG(mode):
        return None
    try:
        with open(head, "rb") as handle:
            data = handle.read()
    except OSError:
        return None
    tail = data[:-1] if data.endswith(b"\n") else data
    if tail.endswith(b"\r"):
        # git trims one trailing newline and then one trailing carriage return
        tail = tail[:-1]
    if tail.startswith(b"ref:"):
        rest = tail[4:]
        at = 0
        while at < len(rest) and rest[at] in _HEAD_WS:
            at += 1
        refname = rest[at:]
        written = _write_head_symref(refname)
        if written is None or written != data:
            return None
        name = refname[len(b"refs/heads/") :]
        verdict, oid = _loose_ref_is_id(store, name)
        if verdict is not True:
            return None
        return (
            "branch",
            name.decode("utf-8", errors="surrogateescape"),
            oid,
            store,
        )
    for width in (64, 40):
        if len(tail) >= width and all(byte in _OCTETS for byte in tail[:width]):
            written = _write_head_oid(tail[:width])
            if written is None or written != data:
                return None
            return "detached", tail[:width].decode("ascii"), None, store
    return None


def head_name(git_directory: Path) -> tuple[str, str] | None:
    """The name ``HEAD`` of ``git_directory`` carries, in the three answers
    the ruling on the finding widen-rules-order-r5-C1-1 fixes. Four rounds
    ported more of how git *reads* a ``HEAD``, and each round's confirmation
    found a form the port read otherwise than git, so the reader of the name
    stops following git and answers only where it cannot differ: the forms
    git itself writes. It returns

    - ``("branch", name)`` — ``HEAD`` is a regular file and no link, of
      exactly ``ref: refs/heads/`` + *name* + one newline, nothing before,
      between or after; *name* passes :func:`_refname_ok` (git's own check
      of a ref name, so the reftable stub's ``refs/heads/.invalid`` is
      refused among the others); and the loose ref of that name under
      ``refs/heads/`` of the common directory — the one ref store, never a
      linked worktree's own directory (:func:`_ref_store`) — where it
      exists, is a regular file and no link, of exactly 40 or 64 lower-case
      hexadecimal digits and one newline, so the branch is no symbolic ref;
      where no loose file exists the branch is packed or unborn, and a
      packed ref is never symbolic — while a ref store whose identity
      cannot be read, a ref whose reading fails otherwise than by absence,
      and a ``packed-refs`` that exists but cannot be read, answer ``None``
      (the finding widen-rules-order-r5-C1-1);
    - ``("detached", id)`` — ``HEAD`` is a regular file and no link, of
      exactly 40 or 64 lower-case hexadecimal digits and one newline;
    - ``None`` — unreadable: every other state of the file, a link, another
      spacing, a carriage return, a NUL, a second line, upper-case digits, a
      name git refuses, a target outside ``refs/heads/``, a branch whose
      loose file is a symbolic ref, a link or anything but an id, a file
      that cannot be read. Merge-guard judges an unreadable head as a
      guarded branch; no caller is given another name than git's own.

    No decode, strip, split or pattern of Python stands between the bytes
    and the answer but a comparison of bytes; the decode to ``str`` of the
    answered name carries the bytes through unchanged. The *verdict* of a
    ``HEAD`` — which directory is a repository — stays with
    :func:`read_head`, which the ruling does not touch."""
    reading = _head_name_and_loose_id(git_directory)
    if reading is None:
        return None
    return reading[0], reading[1]


def _loose_ref_is_id(store: Path, name: bytes) -> tuple[bool | None, str | None]:
    """Whether the loose ref ``refs/heads/<name>`` of ``store`` — the one
    ref store the reading of ``HEAD`` used, the common directory a
    ``commondir`` file names, never a linked worktree's own directory
    (:func:`_ref_store`) — is, where it exists, a regular file and no link,
    of exactly 40 or 64 lower-case hexadecimal digits and one newline; and
    the id it holds, handed back from the one reading of the file, so
    :func:`head_sha` never opens it a second time (the finding
    fix-git-forms-C1-4). The pair of the verdict and the id:
    ``(True, id)`` — the file is there and is an id and one newline;
    ``(True, None)`` — no loose ref of the name exists at all: the branch is
    packed or unborn, and a packed ref is never symbolic; ``(False,
    None)`` — the file is there and is anything but an id and one newline, a
    symbolic ref among the others; ``(None, None)`` — unknown, unreadable:
    any OSError other than the errors of absence (a ``refs/heads`` of mode
    000, a name too long), and the callers call the head unreadable (the
    finding widen-rules-order-r5-C1-1)."""
    decoded = name.decode("utf-8", errors="surrogateescape")
    loose = store / "refs" / "heads" / decoded
    try:
        mode = os.lstat(loose).st_mode
    except (FileNotFoundError, NotADirectoryError):
        pass  # absent: the packed file, or an unborn branch
    except OSError:
        return None, None
    else:
        if not stat.S_ISREG(mode):
            return False, None  # a symbolic ref, a link, a directory
        try:
            with open(loose, "rb") as handle:
                data = handle.read()
        except (FileNotFoundError, NotADirectoryError):
            pass  # gone between the lstat and the read: packed or unborn
        except OSError:
            return None, None
        else:
            if not data.endswith(b"\n"):
                return False, None  # anything but an id and one newline
            oid = _id_of_body(data[:-1])
            if oid is None:
                return False, None
            return True, oid
    try:
        (store / "packed-refs").read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return True, None  # an unborn branch
    except OSError:
        return None, None  # a packed file that exists but cannot be read
    return True, None


def is_git_directory(path: Path) -> bool:
    """Whether ``path`` is a git directory as git's own discovery accepts one
    (``setup.c``'s ``is_git_directory``, the check the finder
    ``setup_git_directory`` makes on each candidate): a ``HEAD`` that
    :func:`read_head` takes, and ``objects/`` and ``refs/`` found under
    the common directory when a ``commondir`` file names one, under the
    directory itself otherwise — never the candidate's own beside it (the
    findings widen-rules-order-r4-C2-3, widen-rules-order-r5-C1-1). A
    ``commondir`` that exists but cannot be read, or is not in the form git
    writes, leaves the common directory unknown and the candidate *taken*
    (the ruling on the finding widen-rules-order-r7-C1-2, which asks for
    ``head_name`` ``None`` judged guarded, not for the candidate walked
    past): :func:`worktree_root` stops at such a directory instead of
    judging an outer worktree's branch for it, :func:`_ref_store` answers
    ``None``, and :func:`head_name` answers ``None`` — a guarded branch —
    wherever the branch is asked."""
    if read_head(path / "HEAD") is None:
        return False
    ok, text = _read_common_dir(path)
    if not ok:
        return True  # taken; the branch read judges it guarded
    if text is None:
        base = path
    else:
        target = Path(text)
        base = target if target.is_absolute() else path / target
    return (base / "objects").is_dir() and (base / "refs").is_dir()


def git(
    ctx: "Ctx",
    args: tuple[str, ...] | list[str],
    cwd: str | Path,
    stdin: bytes | None = None,
) -> subprocess.CompletedProcess:
    """The one ``git`` subprocess a rule may start, at 1.5 s. A second call in
    one rule raises: the budget is the rule's, and the loop resets it.
    ``stdin``, when given, is passed to the process as its input and the
    answer comes back as ``bytes`` (``text=False``) — the batch protocols
    read frames, never text (finding fix-create-own-file-C2-1); without it
    the call answers as it always has, decoded text."""
    if ctx.git_budget_used:
        raise RuntimeError(
            "a rule may start at most one git subprocess per call (hooks.md 2.4)"
        )
    ctx.git_budget_mark_used()
    return subprocess.run(
        ["git", *[str(argument) for argument in args]],
        cwd=str(cwd),
        input=stdin,
        capture_output=True,
        text=stdin is None,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
