"""The one writer of patch files (plan gates.md 3.5; ORDER.md section 3, "A
patch file").

Green and delivery write patches no other way. The name says the range:
``diff.<head12>.patch`` for the story's base to its head, ``diff.<since12>-<head12>.patch``
for a ``--since`` range, so a narrowed patch never replaces the whole patch
the next run's full review is given (finding PL4-6). The bytes the patch
holds are :func:`read_patch`'s — one rule for the reviewer's patch whoever
writes it, :func:`write_patch` and ``state/handcommits.py`` alike
(ORCH-1558) — and the text those bytes become is :func:`patch_text`'s —
one rule for the writers, the single-repository writer and the hub's
joined release diff alike (ORCH-1679).
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from ..state import gitrun
from ..state.gate_evidence import evidence_dir

__all__ = ["patch_text", "read_patch", "write_patch"]

#: A blob whose first 8,000 bytes hold a NUL byte is binary — git's own
#: heuristic, xdiff's ``buffer_is_binary`` — and its section keeps git's
#: own words in the patch.
NUL_PROBE_BYTES = 8_000

#: The body of a blob the one ``git cat-file --batch`` child of a call may
#: carry past the reader (ORCH-1924): blobs of this many bytes or fewer are
#: prefetched through that one child, each body read whole to keep the
#: child's stream aligned; a larger blob keeps :func:`_blob_head`'s bounded
#: read through a child of its own, for the body's rest would be piped
#: through for nothing. Measured on the mark's tree: the 100 MiB world
#: costs 0.31 s and 222 MiB through the bounded read, where draining it
#: through the batch child cost 2.47 s and 630 MiB.
BATCH_HEAD_BYTES = 1_048_576

#: The bytes of ``:(exclude,top,literal)`` pathspecs one ``git diff`` argv
#: may name (ORCH-1923): a budget that holds under macOS's ~1 MiB argument
#: list and this worker's 2 MiB alike, each pathspec costing its UTF-8
#: bytes, a terminator and a pointer's eight. Paths beyond the budget are
#: not excluded and are read as the base read them.
PATHSPEC_ARGV_BYTES = 262_144

#: The ``index <older>..<newer>`` line of a ``diff --git`` section. The ids
#: are abbreviated; an all-zero side is a file the section adds or deletes.
_INDEX_IDS = re.compile(rb"^index ([0-9a-f]+)\.\.([0-9a-f]+)", re.MULTILINE)

#: The first line of a section, and of nothing a hunk holds: a hunk's lines
#: carry one of ``+-\\`` or a space first.
_HEADER = b"diff --git "

#: The one-line answer of a section in git's own words for a file it read
#: as binary (ORCH-1678): the sides are printed with their ``a/`` and
#: ``b/`` prefixes, ``/dev/null`` for a side the section adds or deletes.
_BINARY_LINE = re.compile(rb"^Binary files (.+) and (.+) differ$", re.MULTILINE)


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


def _blob_head(tree, ident: str) -> bytes:
    """The blob ``ident``'s first :data:`NUL_PROBE_BYTES` bytes, by a
    bounded read (ORCH-1678): one ``git cat-file --batch`` child (the
    reader :func:`state.gitrun.cat_file_batch` opens), the size taken from
    its ``<oid> <type> <size>`` line, then at most
    :data:`NUL_PROBE_BYTES` bytes of the body read — never the whole blob,
    so a changed asset of gigabytes costs the reader kilobytes. An object
    the child answers ``missing`` for, or a malformed header, raises
    :class:`state.gitrun.GitError` as :func:`state.gitrun.git_bytes` did
    (ORCH-1677's ruling): the writer cannot tell what it would write. The
    child is ended through its own handle; what it meets when the pipe it
    writes closes early is not the caller's concern."""
    child = gitrun.cat_file_batch(tree)
    try:
        child.stdin.write(ident.encode("ascii") + b"\n")
        child.stdin.flush()
        child.stdin.close()
        fields = child.stdout.readline().split()
        if len(fields) != 3:
            raise gitrun.GitError(
                "git cat-file: object " + ident + " not found", 128, "")
        want = min(int(fields[2]), NUL_PROBE_BYTES)
        chunks: list = []
        got = 0
        while got < want:
            chunk = child.stdout.read(want - got)
            if not chunk:
                break
            chunks.append(chunk)
            got += len(chunk)
        return b"".join(chunks)
    finally:
        child.stdout.close()
        child.wait()


def _holds_nul(tree, ident: str, cache: dict) -> bool:
    """Whether the blob ``ident`` holds a NUL byte in its first
    :data:`NUL_PROBE_BYTES` bytes — git's own binary heuristic, the blob
    read through a bounded ``cat-file`` read (:func:`_blob_head`,
    ORCH-1678). An all-zero id (the file the section adds or
    deletes) names no blob and is answered no; a fault of the blob read
    rises to the caller as :func:`state.gitrun.git_bytes` raised it
    (ORCH-1677's ruling): the writer cannot tell what it would write, and
    its callers already meet the git error for an unknown commit."""
    if ident.strip("0") == "":
        return False
    if ident not in cache:
        head = _blob_head(tree, ident)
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


def _batch_check_child(tree) -> subprocess.Popen:
    """One ``git cat-file --batch-check`` child in ``tree`` (ORCH-1924):
    fed an object id a line, each answers ``<oid> <type> <size>\\n`` or
    ``<oid> missing\\n`` — the sizes of the call's candidate blobs read by
    one child, where a ``--batch`` child a blob read them one by one. The
    child is ended through its own handle, as :func:`state.gitrun.
    cat_file_batch`'s is; a child the system cannot start raises
    :class:`state.gitrun.GitError` (ORCH-1923), the module's own git fault
    every caller already wraps."""
    try:
        return subprocess.Popen(  # noqa: S603 - the product's own git child
            ["git", "cat-file", "--batch-check"],
            cwd=str(tree),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=gitrun._environment(None),
        )
    except OSError as exc:
        raise gitrun.GitError(
            "git is not available: " + str(exc), 127, str(exc)) from exc


def _blob_sizes(tree, idents: list) -> dict:
    """The sizes of ``idents`` by one ``git cat-file --batch-check`` child
    a call (ORCH-1924): a size of ``-1`` for an object the store answers
    ``missing`` for, nothing for one the child gave no answer to — the
    child's answers end where its stream does, and the unshaped rest is
    read the slow way, by a child of its own a blob. A fault of the child
    rises as :class:`state.gitrun.GitError` (ORCH-1677's ruling)."""
    sizes: dict = {}
    child = _batch_check_child(tree)
    try:
        for ident in idents:
            child.stdin.write(ident.encode("ascii") + b"\n")
            child.stdin.flush()
            fields = child.stdout.readline().split()
            if len(fields) == 3 and fields[2].isdigit():
                sizes[ident] = int(fields[2])
            elif len(fields) == 2 and fields[1] == b"missing":
                sizes[ident] = -1
            else:
                break
    finally:
        child.stdin.close()  # the child reads oids to the end of the stream
        child.stdout.close()
        child.wait()
    return sizes


def _blob_heads(tree, idents: list) -> dict:
    """The first :data:`NUL_PROBE_BYTES` bytes of every blob of
    ``idents``, read through one ``git cat-file --batch`` child a call
    (ORCH-1924), the bodies of these blobs at or under
    :data:`BATCH_HEAD_BYTES` draining whole to keep the child's stream
    aligned for the next query, with only a body's first
    :data:`NUL_PROBE_BYTES` bytes kept (r2-C1-3): the rest of the body is
    read in bounded chunks and dropped, where keeping every whole body
    held the number of the changed binary files times their size. A fault
    of the child rises (:class:`state.gitrun.GitError`, ORCH-1677's
    ruling)."""
    heads: dict = {}
    child = gitrun.cat_file_batch(tree)
    try:
        for ident in idents:
            child.stdin.write(ident.encode("ascii") + b"\n")
            child.stdin.flush()
            fields = child.stdout.readline().split()
            if len(fields) != 3 or not fields[2].isdigit():
                break
            size = int(fields[2]) + 1  # the body, then the blank line
            body: bytearray = bytearray()
            got = 0
            while got < size:
                chunk = child.stdout.read(min(65_536, size - got))
                if not chunk:
                    break
                got += len(chunk)
                if len(body) < NUL_PROBE_BYTES:
                    body += chunk[:NUL_PROBE_BYTES - len(body)]
            heads[ident] = bytes(body)
    finally:
        child.stdin.close()  # the child reads oids to the end of the stream
        child.stdout.close()
        child.wait()
    return heads


def _prefetch(tree, sections: list, cache: dict, missing: set) -> None:
    """Fill ``cache`` and ``missing`` with what the sections' ``index``
    lines name (ORCH-1924): the blobs' sizes by one
    ``git cat-file --batch-check`` child a call, the blobs at or under
    :data:`BATCH_HEAD_BYTES` through one ``cat-file --batch`` child a
    call — where the round before read one child a blob. An object the
    store answers ``missing`` for is named in ``missing``, and nothing
    else: at the exclusion's seat that answer means *not excluded*
    (ORCH-1922), and at every other seat the blob read of a missing id
    keeps ORCH-1677's ruling and raises. An all-zero id names no blob and
    is asked nowhere, as :func:`_holds_nul` has it. A larger blob is left
    to :func:`_blob_head`'s bounded read through a child of its own."""
    idents: list = []
    for section in sections:
        found = _INDEX_IDS.search(section)
        if found is None:
            continue
        for group in (found.group(1), found.group(2)):
            ident = group.decode("ascii")
            if (ident.strip("0") == "" or ident in cache
                    or ident in missing or ident in idents):
                continue
            idents.append(ident)
    if not idents:
        return
    sizes = _blob_sizes(tree, idents)
    small: list = []
    for ident in idents:
        size = sizes.get(ident)
        if size is None:
            continue  # no answer: the blob keeps the slow bounded read
        if size < 0:
            missing.add(ident)
        elif size <= BATCH_HEAD_BYTES:
            small.append(ident)
    if not small:
        return
    for ident, head in _blob_heads(tree, small).items():
        cache[ident] = b"\x00" in head[:NUL_PROBE_BYTES]


def _unheld(section: bytes, missing: set) -> bool:
    """Whether the store answers ``missing`` for a blob of the section's
    ``index`` line — an id no repository of the caller holds, a
    submodule's own blob most commonly (ORCH-1922). At the exclusion's
    seat alone such an object means *not excluded*: the ``--text`` reading
    is asked for the path as the base asked it, and the pairing decides as
    on the base."""
    found = _INDEX_IDS.search(section)
    if found is None:
        return False
    return any(group.decode("ascii") in missing
               for group in (found.group(1), found.group(2)))


def _binary_oneliner(section: bytes) -> bool:
    """Whether the section is git's own one-line answer for a file it read
    as binary: its header, its ``index`` (and mode) lines — a file the
    section adds or deletes carries ``new file mode`` or ``deleted file
    mode`` among them (ORCH-1678) — then the one ``Binary files ... differ``
    line, and nothing a ``--text`` fold would stand in for."""
    lines = section.rstrip(b"\n").split(b"\n")
    if not lines or not lines[0].startswith(_HEADER):
        return False
    body = lines[1:]
    if not body or not body[-1].startswith(b"Binary files "):
        return False
    if not body[-1].endswith(b" differ"):
        return False
    return all(line.startswith(b"index ")
               or line.startswith(b"old mode ")
               or line.startswith(b"new file mode ")
               or line.startswith(b"deleted file mode ")
               or line.startswith(b"new mode ")
               or line.startswith(b"dissimilarity index ")
               for line in body[:-1])


#: The escapes git's ``quote_c_style`` writes in a quoted path, named by
#: their C forms; the octal form ``\ooo`` is decoded apart.
_C_ESCAPES = {b"a": b"\a", b"b": b"\b", b"f": b"\f", b"n": b"\n",
              b"r": b"\r", b"t": b"\t", b"v": b"\v",
              b"\\": b"\\", b'"': b'"'}


def _c_unquote(token: bytes) -> bytes:
    """The path git printed as a C-style quoted string, unquoted to the
    raw bytes it names: the escapes git's ``quote_c_style`` writes —
    ``\\a\\b\\f\\n\\r\\t\\v``, ``\\\\``, ``\\"`` and the three-digit octal
    form, which holds a non-ASCII byte under the default ``core.quotePath``
    — decoded, the enclosing double quotes off."""
    body = token[1:-1]
    out = bytearray()
    at = 0
    while at < len(body):
        here = body[at:at + 1]
        if here != b"\\":
            out += here
            at += 1
            continue
        named = _C_ESCAPES.get(body[at + 1:at + 2])
        if named is not None:
            out += named
            at += 2
            continue
        digits = body[at + 1:at + 4]
        if len(digits) == 3 and all(0x30 <= code <= 0x37 for code in digits):
            out.append(int(digits, 8))
            at += 4
            continue
        out += here
        at += 1
    return bytes(out)


def _side_prefixes(argv: tuple) -> tuple:
    """The printed ``--src-prefix`` and ``--dst-prefix`` of ``argv`` —
    git's own ``a/`` and ``b/`` where it names none — as bytes."""
    src, dst = "a/", "b/"
    for arg in argv:
        if arg.startswith("--src-prefix="):
            src = arg[len("--src-prefix="):]
        elif arg.startswith("--dst-prefix="):
            dst = arg[len("--dst-prefix="):]
    return (src.encode("utf-8", "surrogateescape"),
            dst.encode("utf-8", "surrogateescape"))


def _printed_path(section: bytes, src: bytes, dst: bytes) -> bytes | None:
    """The path the section's ``diff --git`` header prints on its
    ``--dst-prefix`` side, taken the way git wrote it (C1-1): a quoted side
    is unquoted with :func:`_c_unquote`; an unquoted pair is split where
    git's own rule puts the join — both printed sides carry the same path
    where the section renames nothing, ``diff --git <src>P <dst>P``, so
    the split whose sides lose the caller's ``--src-prefix`` and
    ``--dst-prefix`` to equal remainders is the header's — and a rename's
    sides differ, where the ordering key takes the ``--dst-prefix`` side
    where it stands. ``None`` when the header cannot be parsed."""
    rest = section.split(b"\n", 1)[0][len(_HEADER):]
    if rest.startswith(b'"'):
        at = 1
        while at < len(rest):
            here = rest[at:at + 1]
            if here == b"":
                return None
            if here == b"\\":
                at += 2
                continue
            if here == b'"':
                break
            at += 1
        second = rest[at + 1:]
        if rest[at:at + 1] != b'"' or second[:1] != b" ":
            return None
        second = second[1:]
        if not second.startswith(b'"') or not second.endswith(b'"'):
            return None
        side = _c_unquote(second)
        return side[len(dst):] if side.startswith(dst) else side
    for at, here in enumerate(rest):
        if here != 0x20:
            continue
        first, second = rest[:at], rest[at + 1:]
        if (first.startswith(src) and second.startswith(dst)
                and first[len(src):] == second[len(dst):]):
            return second[len(dst):]
    at = rest.rfind(b" " + dst)
    if at <= 0:
        return None
    side = rest[at + 1:]
    return side[len(dst):]


def _without_binary_paths(text_argv: tuple, sections: list) -> tuple:
    """``text_argv`` with a ``:(exclude,top,literal)`` pathspec for every
    changed path of the given sections (ORCH-1678): the ``--text`` reading
    is asked without the paths whose section in git's own words is a
    ``Binary files`` line, so a binary file's content never crosses the
    pipe. Each path is the one its section's own ``diff --git`` header
    prints on the ``--dst-prefix`` side (:func:`_printed_path`, which
    takes it the way git wrote it — a C-style quoted side unquoted, an
    unquoted pair split by git's equal-sides rule — never a greedy split
    of the ``Binary files`` line, whose sides a quoted name or a name
    holding `` and `` would misread); a section whose header cannot be
    parsed names no pathspec, and its ``--text`` reading is asked for it
    — a cost, never a wrong exclusion. The pathspecs are named only while
    their bytes — each with its terminator and a pointer's eight — fit
    :data:`PATHSPEC_ARGV_BYTES` (ORCH-1923); the paths beyond are not
    excluded and are read as the base read them, the answer's bytes equal
    either way, where naming every path of a world of thousands of changed
    files ended the writers and the hub gate by ``OSError: Argument list
    too long`` — no :class:`state.gitrun.GitError`, and no caller wraps
    it."""
    src, dst = _side_prefixes(text_argv)
    specs: list = []
    budget = PATHSPEC_ARGV_BYTES
    for section in sections:
        found = _BINARY_LINE.search(section)
        if found is None:
            continue
        path = _printed_path(section, src, dst)
        if path is None:
            continue
        spec = ":(exclude,top,literal)" + path.decode("utf-8",
                                                      "surrogateescape")
        cost = len(spec.encode("utf-8", "surrogateescape")) + 1 + 8
        if cost > budget:
            break
        budget -= cost
        specs.append(spec)
    if not specs:
        return tuple(text_argv)
    return tuple(text_argv) + ("--",) + tuple(dict.fromkeys(specs))


def _raw_order(tree, base_argv: tuple) -> dict:
    """The changed paths of ``base_argv``'s range in git's own order
    (C1-1, T1): one ``git diff --raw -z`` reading in ``base_argv``'s own
    configuration words — they stay ahead of the subcommand word, and
    ``--raw -z`` stand after it, where round co-final-product-369's argv
    forms open with ``-c key=value`` pairs and ``git -c --raw -z ...`` is
    no git argv at all (r2-C1-1); it obeys ``diff.orderFile`` and the same
    rename detection the readings do, it runs no textconv, and a rename
    is named by its destination. Split on NUL as bytes
    (:func:`state.gitrun.git_bytes`, never the text reader, whose folding
    of a carriage return would answer one order on this tree and another
    on the joined tree for a name that holds one). An argv that names no
    ``diff`` or ``diff-tree`` subcommand, or an answer that parses as no
    raw listing — a planted reading, an empty diff — names no order, and
    the caller keeps the sections it carries."""
    words = list(base_argv)
    at = 0
    while at < len(words) and words[at] not in ("diff", "diff-tree"):
        at += 1
    if at == len(words):
        return {}
    head = words[:at + 1]
    rest = ["-r" if arg == "-p" else arg for arg in words[at + 1:]]
    fields = gitrun.git_bytes(
        tree, *head, "--raw", "-z", *rest).split(b"\0")
    order: dict = {}
    rank = 0
    at = 0
    while at < len(fields):
        head = fields[at]
        at += 1
        if not head.startswith(b":"):
            continue
        words = head[1:].split(b" ")
        if len(words) < 5:
            continue
        path = fields[at] if at < len(fields) else b""
        at += 1
        if words[4][:1] in (b"R", b"C") and at < len(fields):
            path = fields[at]  # the destination names the section
            at += 1
        order[path] = rank
        rank += 1
    return order


def read_patch(tree, base_argv: tuple, text_argv: tuple) -> bytes:
    """The reviewers' patch of ``tree``: one home for the rule the two
    patch writers serve (ORCH-1558), :func:`write_patch` and
    ``state/handcommits.py`` alike. A git child the system cannot start —
    an ``OSError`` of the spawn, an argument list too long among
    them (ORCH-1923) — leaves here as the module's own
    :class:`state.gitrun.GitError`, which every caller already wraps.

    The diff is read twice through :func:`state.gitrun.git_bytes`: in
    ``base_argv``'s words — git's own, the form the repository's
    attributes and git's binary heuristic shape — and in ``text_argv``'s,
    which names ``--text --no-textconv``: a reviewer is not blinded by a
    file of the party it reviews, so every changed line of a file git can
    read as text stands in the patch whatever an attribute of the tree
    (.gitattributes, .git/info/attributes, the caller's GIT_ATTR_SOURCE)
    says about it. The ``--text`` reading is asked without the paths whose
    section in git's own words is one ``Binary files`` line and whose blob
    holds a NUL byte (ORCH-1678) — git has answered its own words for
    them, and their content never crosses the pipe — each such section
    standing in the patch at its own place, in git's own order. The two
    readings are split by :func:`_sections` and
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
    two differ. An excluded section stands at its own place in git's own
    order: a ``--text`` section whose header equals its own pairs with it
    — which stands once, so a pathspec that excludes nothing costs the
    read and never adds a second section (C1-1) — and the answer's order
    is the plain reading's own, which is git's order for every path it
    carries (T1, N1): each ``--text`` section is paired with its plain
    section by header line and stands at its plain section's place, and
    the free excluded and surplus plain sections are plain sections and
    keep their own place — never a compare of the paths the headers print
    for the pairing (r2-C1-2), and never a count of the sections paired.
    Only a ``--text`` section that pairs with no plain section — a file a
    textconv view hides — takes the place one ``git diff --raw -z``
    reading of ``base_argv``'s words gives its path. A section of git's
    own words that the ``--text`` reading lacks stands after the sections
    it does carry. A reading that splits into no section at all — an
    empty diff among it — leaves the ``--text`` words whole: there is
    nothing to pair."""
    try:
        return _patch_bytes(tree, base_argv, text_argv)
    except OSError as exc:
        # ORCH-1923: a git child whose argv the system refuses, or whose
        # start fails otherwise, is the module's own git fault, which every
        # caller already wraps.
        raise gitrun.GitError(
            "git child failed to start: " + str(exc), 127, str(exc)) from exc


def _patch_bytes(tree, base_argv: tuple, text_argv: tuple) -> bytes:
    """The body of :func:`read_patch` — its readings, their pairing and
    the placement of the excluded sections."""
    plain_head, plain_sections = _sections(gitrun.git_bytes(tree, *base_argv))
    # ORCH-1678, the reader's bound: for a section whose file holds a NUL
    # byte in a blob's first 8,000 bytes, git's own words are the one
    # `Binary files` line already — so the --text reading is asked without
    # that path, and the file's whole content never crosses the pipe.
    # ORCH-1924: the candidate blobs' sizes and heads are prefetched by one
    # cat-file --batch-check child and one --batch child a call, where a
    # child a blob read them before. ORCH-1922: an object the store answers
    # `missing` for — a submodule's own blob — is not excluded; the --text
    # reading is asked for the path as the base asked it, and the pairing
    # decides as on the base. Every other seat keeps ORCH-1677's ruling:
    # a fault of the blob read rises.
    cache: dict = {}
    missing: set = set()
    oneliners = [section for section in plain_sections
                 if _binary_oneliner(section)]
    _prefetch(tree, oneliners, cache, missing)
    excluded: list = []
    for section in oneliners:
        if (not _unheld(section, missing)
                and _binary_section(tree, section, cache)):
            excluded.append(section)
    forced = gitrun.git_bytes(tree, *_without_binary_paths(text_argv, excluded))
    forced_head, forced_sections = _sections(forced)
    if not forced_sections and not excluded:
        return forced
    # the excluded sections stand in git's own words at their own place
    # (C1-1): a --text section whose header equals an excluded section's
    # header pairs with it — which stands once, so a pathspec that
    # excludes nothing costs the read and never adds a second section —
    # and every other section of the answer stands by the plain reading's
    # own order (r2, C1-1): that reading is git's own order for every path
    # it carries, a typechange's two sections among them, so each --text
    # section is paired with its plain section by header line (duplicate
    # headers in order) and stands at its plain section's place, and the
    # free excluded and surplus plain sections — plain sections
    # themselves — keep their own place. Only a --text section that pairs
    # with no plain section, a file a textconv view hides, takes the
    # place the --raw -z listing gives its path, on the plain scale.
    # Never a compare of the paths the headers print for the pairing
    # (r2-C1-2), and never a count of the sections paired.
    src, dst = _side_prefixes(text_argv)
    excluded_by_header: dict = {}
    for section in excluded:
        excluded_by_header.setdefault(
            section.split(b"\n", 1)[0], []).append(section)
    forced_left: dict = {}
    for section in forced_sections:
        header = section.split(b"\n", 1)[0]
        forced_left[header] = forced_left.get(header, 0) + 1
    available: dict = dict(forced_left)
    free: list = []
    for section in excluded:
        header = section.split(b"\n", 1)[0]
        if forced_left.get(header, 0):
            forced_left[header] -= 1
            continue
        free.append(section)
    placed = {id(section) for section in excluded}
    surplus_ids: set = set()
    for section in plain_sections:
        if id(section) in placed:
            continue
        header = section.split(b"\n", 1)[0]
        if available.get(header, 0):
            available[header] -= 1
            continue
        surplus_ids.add(id(section))
    plain_by_header: dict = {}
    for section in plain_sections:
        if id(section) in placed:
            continue
        if free and id(section) in surplus_ids:
            continue
        plain_by_header.setdefault(
            section.split(b"\n", 1)[0], []).append(section)
    # The anchor of each --text section is the plain section's place it
    # pairs with — an excluded partner's first, then a plain rival's,
    # duplicates in order, the same pairing the assembly below makes — so
    # no header is parsed for the pairing (r2-C1-2: a rename's mixed
    # quoted header loses nothing).
    plain_index_of: dict = {id(s): i for i, s in enumerate(plain_sections)}
    order: dict = _raw_order(tree, base_argv) if free else {}
    anchors: list = []
    hidden: list = []
    partner_at: dict = {}
    rival_at: dict = {}
    for section in forced_sections:
        header = section.split(b"\n", 1)[0]
        partners = excluded_by_header.get(header, [])
        at = partner_at.get(header, 0)
        if at < len(partners):
            partner_at[header] = at + 1
            anchors.append(plain_index_of[id(partners[at])])
            hidden.append(None)
            continue
        rivals = plain_by_header.get(header, [])
        at = rival_at.get(header, 0)
        if at < len(rivals):
            rival_at[header] = at + 1
            anchors.append(plain_index_of[id(rivals[at])])
            hidden.append(None)
            continue
        path = _printed_path(section, src, dst)
        hidden.append(order.get(path) if (order and path is not None)
                      else None)
        anchors.append(None)
    ranked = [rank for rank in hidden if rank is not None]
    for at, rank in enumerate(hidden):
        if rank is not None:
            # a hidden section's place on the plain scale: the plain
            # sections its listing rank stands after
            anchors[at] = rank - sum(1 for other in ranked if other < rank)

    def _slot(index: int) -> int:
        position = 0
        for seen in anchors:
            if seen is not None and seen <= index:
                position += 1
        return position

    placements: dict = {}
    for section in free:
        placements.setdefault(_slot(plain_index_of[id(section)]),
                              []).append(section)
    for section in plain_sections:
        if id(section) not in surplus_ids:
            continue
        if not free:
            # no listing of the range was read (a planted reading): the
            # surplus sections keep the tail, behind every --text section
            continue
        placed.add(id(section))
        placements.setdefault(_slot(plain_index_of[id(section)]),
                              []).append(section)
    # One place may hold a free excluded section and a surplus plain
    # section — a typechange's two halves among them — and the free
    # sections were appended first and the surplus sections after, which
    # is no order at all: the plain reading's own order settles their
    # standing.
    for bucket in placements.values():
        bucket.sort(key=lambda s: plain_index_of[id(s)])
    unresolved: dict = {}
    parts: list = []
    if plain_head != forced_head:
        parts.append(plain_head)
    parts.append(forced_head)
    for number, section in enumerate(forced_sections):
        parts.extend(placements.get(number, ()))
        header = section.split(b"\n", 1)[0]
        partners = excluded_by_header.get(header)
        if partners:
            parts.append(partners.pop(0))
            continue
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
    parts.extend(placements.get(len(forced_sections), ()))
    for remains in plain_by_header.values():
        parts.extend(remains)
    return b"".join(parts)


def patch_text(raw: bytes) -> bytes:
    """The writers' text rule (WB-flags-core-7): the reader's bytes as one
    patch file's text — one home for :func:`write_patch` and the hub's
    joined release diff alike (ORCH-1679). A diff that decodes
    as UTF-8 is written exactly as the base's writer wrote it
    (WB-flags-core-7): the text reader's own rule applied to the decoded
    text — every ``\\r\\n`` and every lone ``\\r`` a ``\\n``, then one final
    newline off — encoded as UTF-8, so the file is byte for byte
    ``gitrun.git(...).encode("utf-8")`` and a ``\\r`` git gave does not stay
    a ``\\r`` byte: the departure from git's bytes (a text read of this
    file gives exactly ``gitrun.git(...)``'s text). A diff that does not
    decode as UTF-8 (a Latin-1 legacy source, a cp1252 fixture) still passes
    green instead of dying in the writer: where the base's writer crashed,
    git's bytes are kept, with one final newline off."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        # Not UTF-8 (a Latin-1 legacy source, a cp1252 fixture): the base's
        # writer crashed here, so git's bytes are kept, with gitrun.git's
        # trailing-newline rule applied to them (one final newline off).
        return raw[:-1] if raw.endswith(b"\n") else raw
    # The base's writer (WB-flags-core-7): the text reader's own rule,
    # applied to the decoded text — every \r\n and every lone \r a \n,
    # then one final newline off — so the UTF-8 world is byte for byte
    # gitrun.git(...).encode("utf-8"), the base's file.
    diff = text.replace("\r\n", "\n").replace("\r", "\n")
    if diff.endswith("\n"):
        diff = diff[:-1]
    return diff.encode("utf-8")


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
    # the whole patch into the raw branch of the writers' text rule.
    raw = read_patch(
        tree,
        ("diff", "--no-color", "--no-ext-diff", start, head),
        ("diff", "--no-color", "--no-ext-diff", "--text", "--no-textconv",
         start, head))
    write_via_tmp(target, patch_text(raw))
    return str(target if target.is_absolute() else os.path.abspath(target))
