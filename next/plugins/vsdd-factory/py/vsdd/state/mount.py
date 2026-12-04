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
        branch_present = _ref_exists(root, f"refs/heads/{STATE_BRANCH}") or bool(
            remote_holders(root)
        ) or _tracking_ref_exists(root)
        return "unmounted" if branch_present else "none"
    except Exception:  # a broken installation never makes detect raise
        return "none"


def mounted(root) -> bool:
    """True when the state worktree is mounted and on the state branch."""
    return _mount_head_ok(Path(root))


def _tracking_ref_exists(root: Path) -> bool:
    """A remote-tracking ref of the state branch — any
    ``refs/remotes/<name>/<STATE_BRANCH>``, loose or in ``packed-refs`` —
    names the branch present whether or not its remote is still configured
    (the ruling on ORCH-328 b: ``unmounted`` is the safe answer, it tells a
    person to mount, never to set up anew over state that exists). File
    reads only, never raising."""
    for gitdir in _git_dirs(root):
        remotes = gitdir / "refs" / "remotes"
        if remotes.is_dir():
            for path in remotes.rglob(STATE_BRANCH):
                if path.is_file():
                    return True
        packed = _read(gitdir / "packed-refs")
        if packed is not None:
            for line in packed.splitlines():
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("^"):
                    continue
                parts = line.split()
                if len(parts) == 2 and parts[1].startswith("refs/remotes/") \
                        and parts[1].rsplit("/", 1)[-1] == STATE_BRANCH:
                    return True
    return False


def ensure_excludes(root) -> None:
    """Put ``.factory/``, ``.worktrees/`` and ``.claude/worktrees/`` into
    ``.git/info/exclude``.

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
    directories = [b".factory", b".worktrees", b".claude/worktrees"]
    # At a hub each member's path is excluded beside them (plan
    # widen/wave-4/hub-state.md 3.3: a member is excluded from the hub, so
    # its checkouts never show in the hub's git status). Added, never
    # removed, like every line this function writes.
    try:
        from ..config import ConfigError, load as _load
        from .. import hub as vh

        config = _load(root / ".factory" / "factory.toml")
        if vh.is_hub(config):
            for entry in vh.entries(config):
                member_path = entry.get("path", "") if isinstance(entry, dict) else ""
                if member_path:
                    directories.append(member_path.rstrip("/").encode("utf-8"))
    except (ConfigError, OSError):
        pass  # an unreadable configuration: the three base lines stand (WR-16)
    wanted = []
    for directory in directories:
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
    """Mount the existing local state branch at ``<root>/.factory``; raises
    ``GitError``.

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
    raise GitError(
        f"no {STATE_BRANCH} branch exists locally: run vsdd init"
        " (it makes the branch from a remote that holds it)", 1, "")


def state_remotes(root) -> list[str]:
    """The remotes that hold the state branch, sorted (init-detect plan 3.3).

    The names are those ``git remote`` prints; a remote counts when its
    ``refs/remotes/<name>/`` + ``STATE_BRANCH`` ref resolves to a commit,
    read from ``rev-parse --verify --quiet <ref>^{commit}``'s exit: 0 held,
    1 absent (a ref whose object is gone included), anything else a
    ``GitError`` with git's line (finding fix-team-core-C1-3 as
    WR-hub-state-11 measures it). Says who
    holds the branch, never where to push — that is
    ``commits.push_remote``. A branch name like ``x/factory-artifacts``
    never masquerades as a remote: the names come from ``git remote``, not
    from ref names.
    """
    from .gitrun import GitError, git as run_git
    from .remotes import remote_names  # lazy: a facade lookup loads mount alone

    names = remote_names(root, run_git=git)
    held = []
    for name in names:
        try:
            run_git(
                root,
                "rev-parse",
                "--verify",
                "--quiet",
                f"refs/remotes/{name}/{STATE_BRANCH}^{{commit}}",
            )
        except GitError as exc:
            if exc.returncode == 1:
                continue  # absent, or a ref whose object is gone: no fault
            raise  # anything else is git's own line (F5: 128), init's exit 2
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

    One character reader over the common git directory's ``config``, a port
    of git's own config reader (config.c: ``git_parse_source``,
    ``get_base_var``, ``get_extended_base_var``, ``get_value``,
    ``parse_value``; findings WR-team-core-C1-1 and WR-team-core-C2-1),
    measured against git itself by a generated differential
    (``test_team_core_remotes.py``, git 2.50.1). The grammar it keeps:

    - a header is ``[base]``, ``[base "extra"]``, the dotted ``[base.sub]``
      or the combined ``[base.sub "extra"]``. The base lowercases letter by
      letter and holds letters, digits, ``.`` and ``-``; blanks open the
      quoted extra, which keeps every character verbatim behind a backslash,
      and ``]`` must stand right against the extra's closing quote; an
      empty base (``[]``) is a bad config line;
    - wherever git dies with a bad config line, the file yields nothing, as
      git's own reading dies there: ``[ remote "x"]``, ``[remote x]``, a
      blank or any other text between the extra's quote and ``]``, an
      unclosed quote or bracket, a key that starts with anything but a
      letter, an escape that is not one of git's;
    - ``#`` or ``;`` outside quotes comment to the end of the line, and a
      comment never undoes a key;
    - a key line is a letter, then letters, digits or dashes, then its
      ``= value`` when one follows; any key line, valued or not, lists the
      section, as git's remote listing makes a remote at every key of it —
      a section with no key line stays unlisted;
    - a value runs to an unquoted newline: quotes may open and shut, ``#``
      and ``;`` outside quotes comment, and the escapes are ``\\\\``,
      ``\\"``, ``\\n``, ``\\t``, ``\\b`` and the backslash-newline
      continuation, in and out of quotes; the quote state rides across a
      continuation, and the continued line is value text whatever it opens
      with — so a trailing backslash under ``[core]`` or ``[branch "main"]``
      swallows a header just as it does under ``[remote "x"]``;
    - only a ``remote`` section with a subsection can name a holder: the
      dotted part after ``remote`` and the quoted extra join with a dot, so
      ``[remote.Dot]`` names ``dot`` and ``[remote.a "b"]`` names ``a.b``;
      a name whose ref would be no refname git accepts (a leading or
      trailing ``/``, an empty, ``.`` or ``..`` component, a NUL) holds
      nothing — :func:`_ref_exists` never sees a path pathlib would fold,
      and git's ``show-ref --verify`` refuses the name alike;
    - a UTF-8 BOM at the file's head is skipped, and a ``\\r\\n`` pair folds
      to one newline as git's reader folds it.

    A missing configuration, or bytes that are not UTF-8, leave that file
    unlisted; every other fault belongs to git and is asked of git. The
    reader stops at the file's grammar: git's value callbacks (a valueless
    ``remote.<name>.url``, ``.pushurl``, ``.fetch`` or ``.push``; a
    valueless ``[core]`` key) and ``include.path`` are not read, so the
    twin's answer is a report only and init decides with git. An ``OSError``
    of the tree — the configuration's directory, or a ref probe — counts as
    no holder. Sorted, like :func:`state_remotes`.
    """
    root = Path(root)
    try:
        dirs = _git_dirs(root)
    except OSError:
        # A fault of the tree reads as no holder (plan 5.1 row 4, carried
        # over the refs by finding fix-team-core-C1-2).
        return []
    found: list[str] = []
    for gitdir in dirs:
        try:
            # Bytes, decoded by hand: the reader folds a CRLF pair itself, as
            # git's byte reader does, and a lone carriage return rides as the
            # character it is — read_text's universal newlines would fold it
            # behind the reader's back.
            text = (gitdir / "config").read_bytes().decode("utf-8")
        except (OSError, ValueError):
            # ValueError — UnicodeDecodeError among them: bytes that are not
            # UTF-8 are as unreadable as a missing file.
            continue
        for name in _scan_holders(text):
            if name not in found:
                found.append(name)
    held: list[str] = []
    for name in found:
        if not _holder_ref_valid(name):
            continue
        try:
            if _ref_exists(root, f"refs/remotes/{name}/{STATE_BRANCH}"):
                held.append(name)
        except OSError:
            continue  # a fault of the tree reads as no holder
    return sorted(held)


#: Characters git's check_refname_component refuses, beside the control
#: characters: the rules of git-rev-parse(1), "SPECIFYING REVISIONS" and
#: check-refname-format. One rule over the whole ref, in the place of the
#: per-component list it replaces (WR-team-core-C1-1 d1; the 14 measured
#: names of the finding are its differential's slots).
_REF_BAD_CHARS = frozenset(" ~^:?*[]\\\x7f")


def _refname_component_ok(part: str) -> bool:
    """One component of a refname, by git's own rules."""
    if not part or part.startswith(".") or part.endswith(".lock"):
        return False
    if any(ord(character) <= 32 or character in _REF_BAD_CHARS for character in part):
        return False
    if ".." in part or "@{" in part:
        return False
    return True


def _holder_ref_valid(name: str) -> bool:
    """True when ``refs/remotes/<name>/``'s spelling — the whole ref
    ``refs/remotes/<name>/<state branch>`` — is a refname git accepts, by
    the one rule of git's ``check_refname_format`` (finding
    WR-team-core-C1-1 d1: no NUL — a stat raises on it — no empty, ``.``
    or ``..`` component, nothing a component may not carry, no ``..``
    sequence, no ``@{``, no ``.lock`` tail; ``[remote "/x"]`` and
    ``[remote "x/"]`` hold nothing, and so do the names of the
    differential's slots)."""
    if not name or "\x00" in name:
        return False
    ref = f"refs/remotes/{name}/{STATE_BRANCH}"
    if ref.endswith("/") or "//" in ref or ref == "@":
        return False
    return all(_refname_component_ok(part) for part in ref.split("/"))


def _holder_name(base: str, extra: str | None) -> str | None:
    """The remote name a section header names: the dotted part after
    ``remote`` and the quoted extra join with a dot. A base that is not
    ``remote`` names no holder, and neither does a ``remote`` base with no
    subsection at all (``[remote]``)."""
    if extra is None:
        if not base.startswith("remote.") or len(base) == 7:
            return None
        return base[7:]
    if base == "remote":
        return extra
    if base.startswith("remote."):
        return base[7:] + "." + extra
    return None


class _BadConfig(Exception):
    """A bad config line: git's reader dies there and so does the file's."""


def _scan_holders(text: str) -> list[str]:
    """The remote names a ``remote`` section of the text names, in the order
    of the file — one pass over the whole text, a port of git's ``config.c``
    reader reduced to the facts :func:`remote_holders` reads. Any key line
    of a section, valued or not, marks it (git's remote.c makes the remote
    at every key of it); a section with no key line stays unlisted. A bad
    config line loses the whole file, as git's own reading dies there."""
    names: list[str] = []
    pos = 0
    eof = False

    def next_char() -> str:
        """get_next_char: a ``\\r\\n`` pair folds to one newline, a lone
        ``\\r`` stands for itself, and the end of the text yields one final
        newline and then keeps the end-of-file flag up."""
        nonlocal pos, eof
        if pos >= len(text):
            eof = True
            return "\n"
        char = text[pos]
        pos += 1
        if char == "\r" and pos < len(text) and text[pos] == "\n":
            pos += 1
            return "\n"
        return char

    def bad() -> None:
        raise _BadConfig

    def extra() -> str:
        """get_extended_base_var: blanks, then the quoted subsection, which
        keeps every character verbatim behind a backslash, then the closing
        bracket right against the quote. The blanks are SP, HT and CR —
        git's set; a VT or FF here is a bad config line."""
        char = next_char()
        while char in " \t\r":
            char = next_char()
        if char != '"':
            bad()  # the quoted extra never opened (or the line ended)
        chunks: list[str] = []
        while True:
            char = next_char()
            if char == "\n":
                bad()  # the quoted extra never closed on its line
            if char == '"':
                if next_char() != "]":
                    bad()
                return "".join(chunks)
            if char == "\\":
                char = next_char()
                if char == "\n":
                    bad()  # an escape never runs past the line's end
            chunks.append(char)

    def header() -> str | None:
        """get_base_var: the dotted base, lowercase, then the optional
        quoted extra. Returns the remote name a ``remote`` section's
        subsection spells, or ``None`` for every other section. The blanks
        between the base and the extra are SP, HT and CR — git's set — and
        a header that closes on an empty base is a bad config line."""
        base: list[str] = []
        while True:
            char = next_char()
            if char == "]":
                if not base:
                    bad()  # git: an empty base (var->len < 1) is a bad line
                return _holder_name("".join(base), None)
            if char == "\n":
                bad()  # the header never closed
            if char in " \t\r":
                return _holder_name("".join(base), extra())
            if "A" <= char <= "Z":
                base.append(chr(ord(char) + 32))
            elif "a" <= char <= "z" or "0" <= char <= "9" or char in ".-":
                base.append(char)
            else:
                bad()  # a character no header may hold

    def escape_value() -> None:
        """The one escape rule of values, quoted or not: backslash plus
        newline continues the value on the next line, the letters ``n``,
        ``t``, ``b`` and the pair's own quote and backslash escape, and any
        other pair is a bad config line."""
        char = next_char()
        if char == "\n":
            return  # the value continues; a quote stays open across lines
        if char not in '"\\ntb':
            bad()

    def parse_value() -> None:
        """parse_value: value text to the line's end, quotes opening and
        shutting, ``#`` and ``;`` starting a comment outside quotes, and
        escapes by :func:`escape_value`."""
        quoted = False
        comment = False
        while True:
            char = next_char()
            if char == "\n":
                if quoted:
                    bad()  # a quote never crosses a newline
                return
            if comment:
                continue
            if char == '"':
                quoted = not quoted
                continue
            if char == "\\":
                escape_value()
                continue
            if not quoted and char in "#;":
                comment = True

    def key_line(first: str) -> None:
        """get_value: the key's name, then its ``= value`` when there is
        one. A key with no value counts all the same: git's remote.c makes
        the remote at every key of the section (finding fix-team-core-C1-1).
        Only SP and HT are skipped before the value's sign — git's set; a
        CR, VT or FF there is a bad config line."""
        char = first
        while ("a" <= char <= "z" or "0" <= char <= "9" or "A" <= char <= "Z"
               or char == "-"):
            char = next_char()
        while char in " \t":
            char = next_char()
        if char == "\n":
            return
        if char != "=":
            bad()  # junk where the value's sign stands
        parse_value()

    holder: str | None = None
    keyed = False

    def close_section() -> None:
        nonlocal holder, keyed
        if holder is not None and keyed and holder not in names:
            names.append(holder)
        holder = None
        keyed = False

    if text.startswith("﻿"):
        pos = 1  # git's reader skips a UTF-8 BOM at the file's head
    try:
        comment = False
        while True:
            char = next_char()
            if char == "\n":
                if eof:
                    break  # the file is read
                comment = False
                continue
            if comment:
                continue
            if char in " \t\r":  # git's blanks; a VT or FF is a bad line
                continue
            if char in "#;":
                comment = True
                continue
            if char == "[":
                close_section()
                holder = header()
                keyed = False
                comment = False
                continue
            if not ("a" <= char <= "z" or "A" <= char <= "Z"):
                bad()  # git: a key line starts with a letter
            key_line(char)
            keyed = True
    except _BadConfig:
        return []
    close_section()
    return names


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
