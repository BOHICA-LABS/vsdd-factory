"""The one writer of patch files (plan gates.md 3.5; ORDER.md section 3, "A
patch file").

Green and delivery write patches no other way. The name says the range:
``diff.<head12>.patch`` for the story's base to its head, ``diff.<since12>-<head12>.patch``
for a ``--since`` range, so a narrowed patch never replaces the whole patch
the next run's full review is given (finding PL4-6).
"""

from __future__ import annotations

import os
from pathlib import Path

from ..state.gate_evidence import evidence_dir

__all__ = ["write_patch"]


def write_patch(project, subject: str, base: str, head: str, *, tree, since: str = "") -> str:
    """Write ``git diff --no-color --no-ext-diff <since or base> <head>`` of
    ``tree`` into the subject's evidence directory, by rename, and return the
    absolute path. The diff is read through :func:`gitrun.git_bytes` once. A
    diff that decodes as UTF-8 is written exactly as the base's writer wrote
    it (WB-flags-core-7): the text reader's own rule applied to the decoded
    text — every ``\\r\\n`` and every lone ``\\r`` a ``\\n``, then one final
    newline off — encoded as UTF-8, so the file is byte for byte
    ``gitrun.git(...).encode("utf-8")`` and a ``\\r`` git gave does not stay
    a ``\\r`` byte here: the departure from git's bytes (a text read of this
    file gives exactly ``gitrun.git(...)``'s text). A diff that does not
    decode as UTF-8 (a Latin-1 legacy source, a cp1252 fixture) still passes
    green instead of dying in the writer: where the base's writer crashed,
    git's bytes are kept, with one final newline off. An empty diff is an
    empty file; :class:`GitError` for an unknown commit. Two writers at once
    never collide: the temporary file is the store's, unique per writer, and
    the rename is atomic."""
    from ..state import gitrun
    from ..state.store import write_via_tmp

    tree = Path(tree)
    start = since or base
    stem = f"{head[:12]}.patch" if not since else f"{since[:12]}-{head[:12]}.patch"
    directory = evidence_dir(project, subject)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"diff.{stem}"
    raw = gitrun.git_bytes(tree, "diff", "--no-color", "--no-ext-diff", start, head)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        # Not UTF-8 (a Latin-1 legacy source, a cp1252 fixture): the base's
        # writer crashed here, so git's bytes are kept, with gitrun.git's
        # trailing-newline rule applied to them (one final newline off).
        diff = raw[:-1] if raw.endswith(b"\n") else raw
    else:
        # The base's writer (WB-flags-core-7): the text reader's own rule,
        # applied to the decoded text — every \r\n and every lone \r a \n,
        # then one final newline off — so the UTF-8 world is byte for byte
        # gitrun.git(...).encode("utf-8"), the base's file.
        diff = text.replace("\r\n", "\n").replace("\r", "\n")
        if diff.endswith("\n"):
            diff = diff[:-1]
        diff = diff.encode("utf-8")
    write_via_tmp(target, diff)
    return str(target if target.is_absolute() else os.path.abspath(target))
