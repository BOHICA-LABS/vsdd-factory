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
    "is_git_directory",
    "read_head",
    "head_name",
]

GIT_TIMEOUT_SECONDS = 1.5


def worktree_root(path: str | Path) -> Path | None:
    """The nearest directory (upwards) that holds a ``.git`` naming a git
    directory — a ``.git`` that fails git's own test is walked past, as
    git's ``setup_git_directory`` goes on upwards (the finding
    widen-rules-order-r4-C2-3)."""
    current = Path(os.path.abspath(path))
    if current.is_file():
        current = current.parent
    while True:
        if (current / ".git").exists() and git_dir(current) is not None:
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
    the name (:func:`head_name`, which answers only the forms git itself
    writes): a branch resolves through its loose ref, then a packed ref, in
    the one ref store :func:`_ref_store` names — the common directory, where
    git reads a branch's ref, never a linked worktree's own directory, so a
    story worktree on a branch resolves too, the case the story runner works
    in; a detached id is returned as the reader read it; an unreadable
    ``HEAD`` names no commit, and an unborn branch none. Only the errors of
    absence say a ref file is not there; any other OSError answers ``None``
    (the finding widen-rules-order-r5-C1-1). A packed line is taken only as
    exactly 40 or 64 lower-case hexadecimal digits, one space and the full
    ref name — anything else in the place of an id answers ``None``, never
    the file's own text (the finding widen-rules-order-r5-C1-1)."""
    root = worktree_root(path)
    if root is None:
        return None
    resolved = git_dir(root)
    if resolved is None:
        return None
    answer = head_name(resolved)
    if answer is None:
        return None
    kind, value = answer
    if kind == "detached":
        return value
    store = _ref_store(resolved)
    if store is None:
        return None
    loose = store / "refs" / "heads" / value
    try:
        with open(loose, "rb") as handle:
            data = handle.read()
    except (FileNotFoundError, NotADirectoryError):
        data = None  # not here: the packed file, or an unborn branch
    except OSError:
        return None  # unreadable beats a guess
    if data is not None:
        if not data.endswith(b"\n"):
            return None
        oid = _id_of_body(data[:-1])
        if oid is None:
            return None  # present but no id: unreadable, never garbage
        return oid
    ref = "refs/heads/" + value
    return _packed_id(store, ref.encode("utf-8", "surrogateescape"))


def _packed_id(store: Path, ref: bytes) -> str | None:
    """The id the ``packed-refs`` of ``store`` holds for ``ref``: the line
    is taken only when it is one id of exactly 40 or 64 lower-case
    hexadecimal digits, one space, then the full ref name; a line that
    carries the ref any other way answers ``None``, never its first field
    unchecked (the finding widen-rules-order-r5-C1-1), and so does a
    packed file that cannot be read. ``None`` when the file is absent: an
    unborn branch."""
    try:
        packed = (store / "packed-refs").read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return None
    for line in packed.splitlines():
        if line.startswith(b"^"):
            continue  # the peeled line of the preceding annotated tag
        head, space, tail = line.partition(b" ")
        if space and tail == ref:
            return _id_of_body(head)
    return None


def _read_common_dir(path: Path) -> tuple[bool, str | None]:
    """The text a ``commondir`` file names, read once for every caller: as
    bytes, decoded with ``os.fsdecode``, which accepts any byte string — a
    ``commondir`` no UTF-8 decoder takes made :func:`head_name` raise
    ``UnicodeDecodeError`` through :func:`_loose_ref_is_id` before (the
    finding widen-rules-order-r7-C1-2). ``(True, text)`` — the file names a
    common directory; ``(True, None)`` — it is absent or blank;
    ``(False, None)`` — it exists but cannot be read."""
    try:
        data = (path / "commondir").read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return True, None
    except OSError:
        return False, None
    text = os.fsdecode(data).strip()
    return True, (text or None)


def _ref_store(git_dir: Path) -> Path | None:
    """The one directory the loose refs and ``packed-refs`` of the shared
    branch namespace are read from, as git reads them (refs/files-backend.c
    ``files_ref_path``, ``REF_TYPE_NORMAL``): the common directory when a
    ``commondir`` file names one, the git directory itself otherwise —
    never a linked worktree's own directory, where a private
    ``refs/heads/<branch>`` or a private ``packed-refs`` would speak for a
    branch git does not read (the finding widen-rules-order-r5-C1-1).
    ``None`` when the ``commondir`` exists but cannot be read: the store is
    unknown, and the callers answer unreadable."""
    ok, text = _read_common_dir(git_dir)
    if not ok:
        return None
    if text is None:
        return git_dir
    target = Path(text)
    if not target.is_absolute():
        target = git_dir / target
    return Path(os.path.normpath(target))


def git_dir(root: Path) -> Path | None:
    """The git directory behind a checkout or linked worktree: the ``.git``
    directory itself, or the ``gitdir:`` target of the ``.git`` file joined to
    ``root`` when it is relative (git >= 2.48's ``worktree.useRelativePaths``).
    The one resolver of a place's git directory; the hook reader
    (``hooks.gitcmd``) reads it through this public name
    (the finding WR-rules-order-C2-2). A candidate is returned only when it
    passes :func:`is_git_directory` — git's own test of one (the finding
    widen-rules-order-r4-C2-1) — and ``None`` otherwise."""
    dot_git = root / ".git"
    try:
        if dot_git.is_file():
            content = dot_git.read_text(encoding="utf-8").strip()
            if not content.startswith("gitdir:"):
                return None
            gitdir = Path(content[len("gitdir:") :].strip())
            candidate = gitdir if gitdir.is_absolute() else root / gitdir
            candidate = Path(os.path.normpath(candidate))
            return candidate if is_git_directory(candidate) else None
        if dot_git.is_dir():
            return dot_git if is_git_directory(dot_git) else None
    except OSError:
        return None
    return None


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
    if not data.endswith(b"\n"):
        return None
    body = data[:-1]
    if body.startswith(_SYMREF_FORM):
        name = body[len(_SYMREF_FORM) :]
        if not _refname_ok(name):
            return None
        if _loose_ref_is_id(git_directory, name) is not True:
            return None
        return "branch", name.decode("utf-8", errors="surrogateescape")
    oid = _id_of_body(body)
    if oid is not None:
        return "detached", oid
    return None


def _loose_ref_is_id(git_directory: Path, name: bytes) -> bool | None:
    """Whether the loose ref ``refs/heads/<name>`` of the one ref store —
    the common directory a ``commondir`` file names, never a linked
    worktree's own directory (:func:`_ref_store`) — is, where it exists, a
    regular file and no link, of exactly 40 or 64 lower-case hexadecimal
    digits and one newline. ``True`` when no loose ref of the name exists at
    all: the branch is packed or unborn, and a packed ref is never symbolic
    — but only the errors of absence, ``FileNotFoundError`` and
    ``NotADirectoryError``, say the file is not there: any other OSError (a
    ``refs/heads`` of mode 000, a name too long) and a ``packed-refs`` that
    exists but cannot be read leave the answer unknown, ``None``, and
    :func:`head_name` calls the head unreadable (the finding
    widen-rules-order-r5-C1-1)."""
    store = _ref_store(Path(git_directory))
    if store is None:
        return None  # a commondir that cannot be read
    decoded = name.decode("utf-8", errors="surrogateescape")
    loose = store / "refs" / "heads" / decoded
    try:
        mode = os.lstat(loose).st_mode
    except (FileNotFoundError, NotADirectoryError):
        pass  # absent: the packed file, or an unborn branch
    except OSError:
        return None
    else:
        if not stat.S_ISREG(mode):
            return False  # a symbolic ref, a link, a directory
        try:
            with open(loose, "rb") as handle:
                data = handle.read()
        except (FileNotFoundError, NotADirectoryError):
            pass  # gone between the lstat and the read: packed or unborn
        except OSError:
            return None
        else:
            if not data.endswith(b"\n") or _id_of_body(data[:-1]) is None:
                return False  # anything but an id and one newline
            return True
    try:
        (store / "packed-refs").read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        return True  # an unborn branch
    except OSError:
        return None  # a packed file that exists but cannot be read
    return True


def _common_dir(path: Path) -> Path | None:
    """The common directory a ``commondir`` file names, absolute or relative
    to ``path``, read through :func:`_read_common_dir`; ``None`` when the
    file is absent, names nothing, or cannot be read — the named directory,
    not the file's decodability, decides, so a ``commondir`` no UTF-8
    decoder accepts names a directory like any other and a candidate whose
    named directory holds no ``objects/`` and ``refs/`` fails
    :func:`is_git_directory` as git's own does (the finding
    widen-rules-order-r7-C1-2)."""
    ok, text = _read_common_dir(path)
    if not ok or text is None:
        return None
    target = Path(text)
    if not target.is_absolute():
        target = path / target
    return Path(os.path.normpath(target))


def is_git_directory(path: Path) -> bool:
    """Whether ``path`` is a git directory as git's own discovery accepts one
    (``setup.c``'s ``is_git_directory``, the check the finder
    ``setup_git_directory`` makes on each candidate): a ``HEAD`` that
    :func:`read_head` takes, and ``objects/`` and ``refs/`` found under
    the common directory when a ``commondir`` file names one, under the
    directory itself otherwise — never the candidate's own beside it (the
    findings widen-rules-order-r4-C2-3, widen-rules-order-r5-C1-1)."""
    if read_head(path / "HEAD") is None:
        return False
    common = _common_dir(path)
    base = common if common is not None else path
    return (base / "objects").is_dir() and (base / "refs").is_dir()


def git(ctx: "Ctx", args: tuple[str, ...] | list[str], cwd: str | Path) -> subprocess.CompletedProcess:
    """The one ``git`` subprocess a rule may start, at 1.5 s. A second call in
    one rule raises: the budget is the rule's, and the loop resets it."""
    if ctx.git_budget_used:
        raise RuntimeError(
            "a rule may start at most one git subprocess per call (hooks.md 2.4)"
        )
    ctx.git_budget_mark_used()
    return subprocess.run(
        ["git", *[str(argument) for argument in args]],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
