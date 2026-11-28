"""The state branch and the five project conditions (topics/state-directory.md).

State lives on the branch ``factory-artifacts``, mounted as a git worktree at
``<project root>/.factory``. Everything here reads files: no subprocess, so
:func:`detect` works wherever ``git`` is not on ``PATH`` and never raises.
The five conditions — ``none``, ``legacy``, ``ready``, ``partial``,
``unmounted`` — are the ones every design uses; ``partial`` has one cause, a
broken mount.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from .gitrun import GitError, git

__all__ = ["detect"]  # the facade publishes the state-api names only

STATE_BRANCH = "factory-artifacts"
#: Where `init --fresh` parks the old state branch (command:init).
RC_BRANCH = "factory-artifacts-rc"

_HEAD_LINE = f"ref: refs/heads/{STATE_BRANCH}"


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        # ValueError — UnicodeDecodeError among them: bytes that are not
        # UTF-8 are as unreadable as a missing file, and every caller wants
        # None, not a crash, for one (the finding on the non-UTF-8
        # .factory/.git that made plain init die with an internal error).
        return None


def _resolve_gitdir(git_path: Path) -> Path | None:
    """The git directory a ``.git`` file points at (a linked worktree)."""
    content = _read(git_path)
    if content is None or not content.startswith("gitdir:"):
        return None
    target = Path(content[len("gitdir:") :].strip())
    if not target.is_absolute():
        target = git_path.parent / target
    return target


def _git_dirs(root: Path) -> list[Path]:
    """The repositories whose refs belong to ``root``: the ``.git`` directory
    itself, or a linked worktree's gitdir plus its common directory."""
    git_path = root / ".git"
    dirs: list[Path] = []
    if git_path.is_dir():
        dirs.append(git_path)
    elif git_path.is_file():
        gitdir = _resolve_gitdir(git_path)
        if gitdir is not None:
            dirs.append(gitdir)
            common = _read(gitdir / "commondir")
            if common is not None and common.strip():
                candidate = Path(common.strip())
                if not candidate.is_absolute():
                    candidate = gitdir / candidate
                dirs.append(candidate)
    return dirs


def _ref_exists(root: Path, ref: str) -> bool:
    """A ref is its loose file or a line of ``packed-refs``: file reads only."""
    for gitdir in _git_dirs(root):
        loose = gitdir / ref
        if loose.is_file():
            return True
        packed = _read(gitdir / "packed-refs")
        if packed is not None:
            for line in packed.splitlines():
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("^"):
                    continue
                parts = line.split()
                if len(parts) == 2 and parts[1] == ref:
                    return True
    return False


def _mount_head_ok(root: Path) -> bool:
    """The mount test: ``.factory/.git`` points at a worktree whose ``HEAD``
    is ``refs/heads/factory-artifacts``."""
    pointer = _read(root / ".factory" / ".git")
    if pointer is None or not pointer.startswith("gitdir:"):
        return False
    gitdir = Path(pointer[len("gitdir:") :].strip())
    if not gitdir.is_absolute():
        gitdir = root / ".factory" / gitdir
    head = _read(gitdir / "HEAD")
    return head is not None and head.strip() == _HEAD_LINE


def detect(root) -> str:
    """One of the five conditions of topics/state-directory.md, by file reads
    only; never raises."""
    try:
        root = Path(root)
        state = root / ".factory"
        config_file = state / "factory.toml"
        legacy_file = state / "STATE.md"
        if state.is_dir():
            if config_file.is_file():
                return "ready" if _mount_head_ok(root) else "partial"
            if legacy_file.is_file():
                return "legacy"
        branch_present = _ref_exists(root, f"refs/heads/{STATE_BRANCH}") or _ref_exists(
            root, f"refs/remotes/origin/{STATE_BRANCH}"
        ) or bool(remote_holders(root))
        return "unmounted" if branch_present else "none"
    except Exception:  # a broken installation never makes detect raise
        return "none"


def mounted(root) -> bool:
    """True when the state worktree is mounted and on the state branch."""
    return _mount_head_ok(Path(root))


def ensure_excludes(root) -> None:
    """Put ``.factory/`` and ``.worktrees/`` into ``.git/info/exclude``.

    The file is read and written as bytes: an exclude file that is not UTF-8
    (a Latin-1 file name, say) keeps every byte the person wrote, and is
    never mistaken for an empty one — the finding on the lost ignore lines.
    The file is rewritten atomically through a temporary file, and a missing
    trailing newline on the person's own lines is repaired first, so an
    appended pattern can never glue onto the last one.
    """
    root = Path(root)
    info = root / ".git" / "info"
    info.mkdir(parents=True, exist_ok=True)
    path = info / "exclude"
    try:
        current = path.read_bytes()
    except FileNotFoundError:
        current = b""  # no exclude file yet: start one
    lines = current.splitlines()
    wanted = []
    for directory in (b".factory", b".worktrees"):
        line = directory + b"/"
        if line not in lines:
            wanted.append(line)
    if wanted:
        text = current
        if text and not text.endswith(b"\n"):
            text += b"\n"  # b'*.log' must never become b'*.log.factory/'
        text += b"\n".join(wanted) + b"\n"
        temporary = info / "exclude.vsdd-tmp"
        temporary.write_bytes(text)
        os.replace(temporary, path)


def _is_interrupted_mount(state: Path) -> bool:
    """A ``.factory`` holding only the worktree's own ``.git`` pointer: an
    interrupted ``worktree add``, safe to build again from scratch.

    The pointer must be a regular file — a ``.git`` directory is a repository
    of its own and is never removed — whose gitdir is a worktree registration
    of this repository (under the common directory's ``worktrees/``) and
    points back at this ``.factory``. Anything else is somebody's data, and
    the caller must refuse rather than clear it (finding
    S3R-state-core-C1-1: a nested repository lost its history to the rmtree).
    """
    try:
        if sorted(entry.name for entry in state.iterdir()) != [".git"]:
            return False
    except OSError:
        return False
    pointer = state / ".git"
    if not pointer.is_file():
        return False
    gitdir = _resolve_gitdir(pointer)
    if gitdir is None or not gitdir.is_dir():
        return False
    # The registration's own gitdir file must point back at this .factory.
    back = _read(gitdir / "gitdir")
    if back is None:
        return False
    target = Path(back.strip())
    if not target.is_absolute():
        target = gitdir / target
    try:
        if target.resolve() != pointer.resolve():
            return False
        # And the registration must belong to this repository: the gitdir
        # sits under the common directory's worktrees/.
        common = _read(gitdir / "commondir")
        common_dir = Path(common.strip()) if common and common.strip() else gitdir.parent
        if not common_dir.is_absolute():
            common_dir = gitdir / common_dir
        if common_dir.resolve() != (state.parent / ".git").resolve():
            return False
        return gitdir.resolve().parent == (common_dir / "worktrees").resolve()
    except OSError:
        return False


def mount_state(root) -> None:
    """Mount the existing state branch (local, else ``origin``'s) at
    ``<root>/.factory``; raises ``GitError``.

    A ``worktree add`` killed halfway leaves a registered worktree whose
    directory is missing or holds only the ``.git`` pointer; ``prune`` and the
    interrupted-mount check let the next run finish the job instead of failing
    with a missing-but-already-registered worktree.
    """
    root = Path(root)
    target = root / ".factory"
    # An interrupted mount holds only its own .git pointer; clear it first so
    # prune sees a missing worktree, then let prune drop the registration.
    if target.is_dir() and _is_interrupted_mount(target):
        shutil.rmtree(target)
    git(root, "worktree", "prune")
    if _ref_exists(root, f"refs/heads/{STATE_BRANCH}"):
        git(root, "worktree", "add", target, STATE_BRANCH)
        return
    if _ref_exists(root, f"refs/remotes/origin/{STATE_BRANCH}"):
        git(
            root,
            "worktree",
            "add",
            "--track",
            "-b",
            STATE_BRANCH,
            target,
            f"origin/{STATE_BRANCH}",
        )
        return
    raise GitError(f"no {STATE_BRANCH} branch exists locally or on origin", 1, "")


def state_remotes(root) -> list[str]:
    """The remotes that hold the state branch, sorted (init-detect plan 3.3).

    The names are those ``git remote`` prints; a remote counts when its
    ``refs/remotes/<name>/`` + ``STATE_BRANCH`` ref exists. Says who holds
    the branch, never where to push — that is ``commits.push_remote``. A
    branch name like ``x/factory-artifacts`` never masquerades as a remote:
    the names come from ``git remote``, not from ref names. Raises
    ``GitError`` when git fails.
    """
    from .remotes import remote_names  # lazy: a facade lookup loads mount alone

    names = remote_names(root, run_git=git)
    held = []
    for name in names:
        out = git(
            root,
            "show-ref",
            "--verify",
            f"refs/remotes/{name}/{STATE_BRANCH}",
            check=False,
        )
        if out.strip():
            held.append(name)
    return sorted(held)


def rc_push_command(remote: str) -> list[str]:
    """The one push command that moves a remote's state branch aside
    (init-detect plan 3.3; promise P7 to ``records-locks``).

    It makes ``refs/heads/<RC_BRANCH>`` on the remote from the remote's own
    ``factory-artifacts`` and deletes that branch there, so the next push
    creates it afresh. ``core.hooksPath=/dev/null`` keeps a failing ``pre-push``
    from stopping it (probe F7 of the plan).
    """
    return [
        "git",
        "-c",
        "core.hooksPath=/dev/null",
        "push",
        remote,
        f"refs/remotes/{remote}/{STATE_BRANCH}:refs/heads/{RC_BRANCH}",
        f":refs/heads/{STATE_BRANCH}",
    ]


def remote_holders(root) -> list[str]:
    """The remotes whose ``refs/remotes/<name>/`` + ``STATE_BRANCH`` ref
    exists, by file reads only, never raising (plan 3.4; the file twin of
    :func:`state_remotes`, which asks git — tied by the holders test).

    One scanner over the common git directory's ``config``, following git's
    own config.c reader (finding WR-team-core-C1-1; the grammar of plan 5.4
    S1): a section header is ``[<base>]``, ``[<base> "<extra>"]``, the dotted
    ``[<base>.<sub>]`` or the combined ``[<base>.<sub> "<extra>"]``. The
    dotted parts of a header are lowercased and ASCII only, and ``[`` must
    stand right against the base; the quoted extra keeps every character
    verbatim, ``\\"`` and ``\\\\`` being the escapes, and may hold ``#`` and
    ``;``. The subsection is everything after the first dot, so only a
    ``remote`` section with a subsection can name a holder. ``#`` or ``;``
    outside quotes start a comment running to the end of the line, and never
    make a key. A key line is any other non-blank line of the section, or
    the text after a header's ``]``; once a section has a key it stays
    keyed — a comment undoes nothing. A value's trailing backslash continues
    it onto the next physical line, which is therefore value text even when
    it opens with ``[``. A section with no key under it stays unlisted, as
    git's own listing skips it. Sorted, like :func:`state_remotes`.
    """
    try:
        root = Path(root)
        found: list[str] = []
        for gitdir in _git_dirs(root):
            config = gitdir / "config"
            try:
                text = config.read_text(encoding="utf-8")
            except (OSError, ValueError):
                continue
            section: str | None = None
            keyed = False
            continues = False  # a trailing backslash eats the next line
            for line in text.split("\n"):
                if line.endswith("\r"):
                    line = line[:-1]
                if continues:
                    # Value text of the line before, whatever it opens with.
                    continues = _value_ends_open(line)
                    continue
                stripped = line.strip()
                if not stripped or stripped[0] in "#;":
                    continue  # a comment line is no key and undoes none
                if stripped.startswith("["):
                    # Any header bounds the section before it: a remote
                    # with no key under it stays unlisted, as git's own
                    # listing does.
                    if section is not None and keyed and section not in found:
                        found.append(section)
                    section, keyed, continues = _remote_header(stripped)
                    continue
                if section is not None:
                    keyed = True
                    continues = _value_ends_open(stripped)
            if section is not None and keyed and section not in found:
                found.append(section)
        held = [name for name in found if _ref_exists(root, f"refs/remotes/{name}/{STATE_BRANCH}")]
        return sorted(held)
    except Exception:  # a broken installation never makes the twin raise
        return []


def _value_ends_open(line: str) -> bool:
    """Whether a value line's text ends with the backslash that continues it
    onto the next physical line: a trailing ``\\`` outside quotes and
    outside a ``#`` or ``;`` comment. Comments do not continue; ``\\\\`` at
    the end is an escaped backslash, no continuation."""
    quoted = False
    index = 0
    length = len(line)
    while index < length:
        char = line[index]
        if quoted:
            if char == "\\":
                index += 2
                continue
            if char == '"':
                quoted = False
            index += 1
            continue
        if char in "#;":
            return False  # the rest is comment: the line ends here
        if char == '"':
            quoted = True
            index += 1
            continue
        if char == "\\":
            if index + 1 >= length:
                return True  # the value continues on the next line
            index += 2
            continue
        index += 1
    return False


def _lower_header_char(char: str) -> str:
    """Git lowercases the dotted parts of a header byte by byte: ASCII
    letters only, every other character verbatim."""
    if "A" <= char <= "Z":
        return chr(ord(char) + 32)
    return char


def _remote_header(line: str) -> tuple[str | None, bool, bool]:
    """``(name, keyed, continues)`` of a section header line, per git's own
    reader: the subsection of a remote section, whether the header carries a
    key after ``]``, and whether that key's value continues onto the next
    line. ``(None, ...)`` for a header that is not a remote section with a
    subsection, and for anything git itself would call a bad config line
    (plan 5.4, S1; findings WR-team-core-11 and WR-team-core-C1-1)."""
    length = len(line)
    index = 1  # past the '['
    parts: list[str] = []

    def subsection() -> str | None:
        base, dot, name = "".join(parts).partition(".")
        # ``[remote]`` alone names no holder: no dot, no subsection.
        return name if base == "remote" and dot and name else None

    while index < length:
        char = line[index]
        if char == "]":
            keyed, continues = _trails_key(line[index + 1:])
            return subsection(), keyed, continues
        if char in " \t":
            # Extended form: blanks, then a quoted subsection appended after
            # a dot, verbatim; then blanks and the closing bracket.
            index += 1
            while index < length and line[index] in " \t":
                index += 1
            if index >= length or line[index] != '"':
                return None, False, False
            index += 1
            parts.append(".")
            closed = False
            while index < length:
                char = line[index]
                if char == "\\":
                    if index + 1 >= length or line[index + 1] not in ('"', "\\"):
                        return None, False, False
                    parts.append(line[index + 1])
                    index += 2
                    continue
                if char == '"':
                    closed = True
                    index += 1
                    break
                parts.append(char)
                index += 1
            if not closed:
                return None, False, False
            while index < length and line[index] in " \t":
                index += 1
            if index >= length or line[index] != "]":
                return None, False, False
            keyed, continues = _trails_key(line[index + 1:])
            return subsection(), keyed, continues
        if char.isascii() and (char.isalnum() or char in ".-"):
            parts.append(_lower_header_char(char))
            index += 1
            continue
        return None, False, False  # git: bad config line
    return None, False, False  # no closing bracket


def _trails_key(rest: str) -> tuple[bool, bool]:
    """``(keyed, continues)`` for the text after a header's ``]``: a ``#``
    or ``;`` comment and blanks carry no key; any other text is a key on the
    header line, whose value may continue onto the next line."""
    stripped = rest.lstrip()
    if not stripped or stripped[0] in "#;":
        return False, False
    return True, _value_ends_open(stripped)


def track_remote(root, remote: str) -> None:
    """Give the state branch its upstream: ``git branch --track F <remote>/F``
    (plan 3.4; T-JOIN, "The remote chosen becomes the state branch's
    upstream, which is all the sync reads afterwards"). Makes a branch only
    where none is (T2); raises ``GitError``."""
    git(root, "branch", "--track", STATE_BRANCH, f"{remote}/{STATE_BRANCH}")


def is_state_mount(root) -> bool:
    """True when ``<root>/.factory`` is a state mount of this repository;
    never raises (init-detect plan 3.3).

    The four facts of :func:`_is_interrupted_mount` without that function's
    only-the-pointer restriction: the ``.factory/.git`` pointer is a regular
    file, its gitdir is a registration of this repository (under the common
    directory's ``worktrees/``), and the registration points back at this
    ``.factory``. A worktree of some other repository, a nested repository or
    a plain directory fails one fact.
    """
    try:
        state = Path(root) / ".factory"
        pointer = state / ".git"
        if not pointer.is_file():
            return False
        gitdir = _resolve_gitdir(pointer)
        if gitdir is None or not gitdir.is_dir():
            return False
        back = _read(gitdir / "gitdir")
        if back is None:
            return False
        target = Path(back.strip())
        if not target.is_absolute():
            target = gitdir / target
        try:
            if target.resolve() != pointer.resolve():
                return False
            common = _read(gitdir / "commondir")
            common_dir = Path(common.strip()) if common and common.strip() else gitdir.parent
            if not common_dir.is_absolute():
                common_dir = gitdir / common_dir
            if common_dir.resolve() != (state.parent / ".git").resolve():
                return False
            return gitdir.resolve().parent == (common_dir / "worktrees").resolve()
        except OSError:
            return False
    except (OSError, ValueError):
        # OSError: a file the question never needs missing. ValueError —
        # UnicodeDecodeError among them — bytes in .factory/.git that are
        # not UTF-8: still only a false answer, never a raise (3.3, the
        # finding on the OSError-only guards).
        return False
