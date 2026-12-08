"""The one writer of patch files (plan gates.md 3.5; ORDER.md section 3, "A
patch file").

Green and delivery write patches no other way. The name says the range:
``diff.<head12>.patch`` for the story's base to its head, ``diff.<since12>-<head12>.patch``
for a ``--since`` range, so a narrowed patch never replaces the whole patch
the next run's full review is given (finding PL4-6). The bytes the patch
holds are :func:`read_patch`'s — one rule for the reviewer's patch whoever
writes it, :func:`write_patch` and ``state/handcommits.py`` alike
(ORCH-1558).
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from ..state import gitrun
from ..state.gate_evidence import evidence_dir

__all__ = ["read_patch", "write_patch"]

#: A blob whose first 8,000 bytes hold a NUL byte is binary — git's own
#: heuristic, xdiff's ``buffer_is_binary`` — and its section keeps git's
#: own words in the patch.
NUL_PROBE_BYTES = 8_000

#: The ``index <older>..<newer>`` line of a ``diff --git`` section. The ids
#: are abbreviated; an all-zero side is a file the section adds or deletes.
_INDEX_IDS = re.compile(rb"^index ([0-9a-f]+)\.\.([0-9a-f]+)", re.MULTILINE)

#: The first line of a section, and of nothing a hunk holds: a hunk's lines
#: carry one of ``+-\\`` or a space first.
_HEADER = b"diff --git "


def _sections(patch: bytes) -> tuple:
    """The patch's preamble — what stands before its first ``diff --git ``
    line — and its sections, each keeping its own header line. The split
    falls on line starts that follow a line feed and on no other byte: git's
    patch lines end only at ``\\n``, so a lone carriage return inside a
    blob's raw ``--text`` form opens no section
    (co-final-product-307-C2-2). The preamble is measured with the sections
    and is never dropped silently."""
    starts: list = []
    if patch.startswith(_HEADER):
        starts.append(0)
    pos = patch.find(b"\n")
    while pos != -1:
        if patch.startswith(_HEADER, pos + 1):
            starts.append(pos + 1)
        pos = patch.find(b"\n", pos + 1)
    if not starts:
        return patch, []
    preamble = patch[:starts[0]]
    sections = [patch[start:(starts[i + 1] if i + 1 < len(starts) else len(patch))]
                for i, start in enumerate(starts)]
    return preamble, sections


def _holds_nul(tree, ident: str, cache: dict) -> bool:
    """Whether the blob ``ident`` holds a NUL byte in its first
    :data:`NUL_PROBE_BYTES` bytes — git's own binary heuristic, the blob
    read through ``cat-file``. An all-zero id (the file the section adds or
    deletes) names no blob and is answered no; a fault of the blob read
    rises to the caller as :func:`state.gitrun.git_bytes` raised it
    (ORCH-1677's ruling): the writer cannot tell what it would write, and
    its callers already meet the git error for an unknown commit."""
    if ident.strip("0") == "":
        return False
    if ident not in cache:
        head = gitrun.git_bytes(tree, "cat-file", "blob", ident)
        cache[ident] = b"\x00" in head[:NUL_PROBE_BYTES]
    return cache[ident]


def _binary_section(tree, section: bytes, cache: dict) -> bool:
    """Whether the section's file holds a NUL byte in either blob of its
    ``index <older>..<newer>`` line — git's own heuristic, so the section
    keeps git's own words. A section without the line (a pure rename) is
    answered no."""
    ids = _INDEX_IDS.search(section)
    if ids is None:
        return False
    return (_holds_nul(tree, ids.group(1).decode("ascii"), cache)
            or _holds_nul(tree, ids.group(2).decode("ascii"), cache))


def read_patch(tree, base_argv: tuple, text_argv: tuple) -> bytes:
    """The reviewers' patch of ``tree``: one home for the rule the two
    patch writers serve (ORCH-1558), :func:`write_patch` and
    ``state/handcommits.py`` alike.

    The diff is read twice through :func:`state.gitrun.git_bytes`: in
    ``base_argv``'s words — git's own, the form the repository's
    attributes and git's binary heuristic shape — and in ``text_argv``'s,
    which names ``--text --no-textconv``: a reviewer is not blinded by a
    file of the party it reviews, so every changed line of a file git can
    read as text stands in the patch whatever an attribute of the tree
    (.gitattributes, .git/info/attributes, the caller's GIT_ATTR_SOURCE)
    says about it. The two readings are split by :func:`_sections` and
    paired by their header lines — never by position, and no rule on the
    sections' counts hands the ``--text`` reading whole (ORCH-1677,
    co-final-product-307-C2-2). Each ``--text`` section then stands:

    * as git's own words, when its header pairs with a section of git's
      own reading and the file holds a NUL byte in either blob's first
      :data:`NUL_PROBE_BYTES` bytes — for a file no attribute speaks of,
      that is the one ``Binary files a/<file> and b/<file> differ`` line;
      where an attribute makes git read the file as text or through a
      textconv driver, the words are what the base wrote;
    * as its ``--text`` words, when its header pairs and the sections
      agree, and when the header pairs with nothing and the file holds no
      NUL byte;
    * as the section of the same header from one further reading — the
      ``base_argv`` words with ``--no-textconv``, asked at most once a
      call and only then — when the header pairs with nothing and the
      file holds a NUL byte: the filter's view hid the file, and git
      asked without the filter answers its own words for it, the one
      ``Binary files`` line no reviewer or gate reads raw bytes behind.
      Where that reading answers no section for the header either, a
      :exc:`ValueError` is raised — the readings disagree, and the
      writer cannot tell what it would write; no fallback hands the
      ``--text`` section whole (co-final-product-307-r3-C1-1).

    What stands before the first header is measured in both readings and
    kept — the base form's ahead of the ``--text`` form's own where the
    two differ. A section of git's own words that the ``--text`` reading
    lacks stands after the sections it does carry. A reading that splits
    into no section at all — an empty diff among it — leaves the
    ``--text`` words whole: there is nothing to pair."""
    forced = gitrun.git_bytes(tree, *text_argv)
    plain_head, plain_sections = _sections(gitrun.git_bytes(tree, *base_argv))
    forced_head, forced_sections = _sections(forced)
    if not forced_sections:
        return forced
    plain_by_header: dict = {}
    for section in plain_sections:
        plain_by_header.setdefault(section.split(b"\n", 1)[0], []).append(section)
    cache: dict = {}
    unresolved: dict = {}
    parts: list = []
    if plain_head != forced_head:
        parts.append(plain_head)
    parts.append(forced_head)
    for section in forced_sections:
        header = section.split(b"\n", 1)[0]
        rivals = plain_by_header.get(header)
        if rivals:
            plain_section = rivals.pop(0)
            if (plain_section != section
                    and _binary_section(tree, plain_section, cache)):
                parts.append(plain_section)
            else:
                parts.append(section)
            continue
        if _binary_section(tree, section, cache):
            slot = len(parts)
            parts.append(None)
            unresolved.setdefault(header, []).append((slot, section))
        else:
            parts.append(section)
    if unresolved:
        _, filtered_sections = _sections(
            gitrun.git_bytes(tree, *base_argv, "--no-textconv"))
        spare: dict = {}
        for section in filtered_sections:
            spare.setdefault(section.split(b"\n", 1)[0], []).append(section)
        for header, slots in unresolved.items():
            for position, section in slots:
                answers = spare.get(header)
                if not answers:
                    raise ValueError(
                        "read_patch: the --no-textconv reading answers no"
                        " section for " + header.decode("utf-8", "replace")
                        + ": the readings disagree, and the writer cannot"
                        " tell what it would write")
                parts[position] = answers.pop(0)
    for remains in plain_by_header.values():
        parts.extend(remains)
    return b"".join(parts)


def write_patch(project, subject: str, base: str, head: str, *, tree, since: str = "") -> str:
    """Write the review's patch of ``tree`` into the subject's evidence
    directory, by rename, and return the absolute path: the diff of
    ``<since or base>`` to ``head`` as :func:`read_patch` reads it —
    git's own words for a section whose file holds a NUL byte in its
    first 8,000 bytes, the same diff's ``--text --no-textconv`` words for
    every other section (ORCH-1558). The diff is read through
    :func:`read_patch` — git's own words, then the ``--text
    --no-textconv`` words, more than one read, and the candidate blobs
    through ``cat-file`` with them. A diff that decodes
    as UTF-8 is written exactly as the base's writer wrote it
    (WB-flags-core-7): the text reader's own rule applied to the decoded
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
    from ..state.store import write_via_tmp

    tree = Path(tree)
    start = since or base
    stem = f"{head[:12]}.patch" if not since else f"{since[:12]}-{head[:12]}.patch"
    directory = evidence_dir(project, subject)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"diff.{stem}"
    # ORCH-1558, one rule in read_patch: the review's patch is read by a
    # reviewer, and a reviewer is not blinded by a file of the party it
    # reviews — every changed line of a file git can read as text stands in
    # the patch whatever an attribute of the tree (.gitattributes,
    # .git/info/attributes, the caller's GIT_ATTR_SOURCE) says about it, and
    # no textconv filter's view stands in for the file's true bytes, as the
    # evidence's own per-file patch (gates/gatelib.py) reads. A section whose
    # blob holds a NUL byte — git's own heuristic — keeps git's own words,
    # the one 'Binary files' line unless an attribute makes git read the
    # file as text or through a textconv driver (then its words are what the
    # base wrote): the raw --text form would fold the file's whole content,
    # NUL bytes included, into the patch and its non-UTF-8 bytes would drag
    # the whole patch into the raw branch of the text rule below.
    raw = read_patch(
        tree,
        ("diff", "--no-color", "--no-ext-diff", start, head),
        ("diff", "--no-color", "--no-ext-diff", "--text", "--no-textconv",
         start, head))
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
