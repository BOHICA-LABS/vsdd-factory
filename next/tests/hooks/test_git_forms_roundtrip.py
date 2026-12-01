"""The round trip of the git-form readers (the ruling on the finding
fix-git-forms-C2-1): each of the four readers — ``HEAD``, the ``.git``
pointer, ``commondir``, ``packed-refs`` — has one writer that writes its
answer back in the one form git writes, and the reader answers only bytes
equal to that writing; and every file the installed git writes is read, and
answers git's own answer.

The property's oracle is a second, independent definition of each written
form — one regular grammar per file — so a writer that admits too much (a
refusal of a form git does not write that lost its check) or refuses too much
(a form git writes gone from the writer) fails it either way. It is run over
drawn single-byte mutations of each written form (insert, delete, or replace,
with newline, carriage return, tab, space, vertical tab, NUL and a non-hex
letter, a case flip), a line doubled, and the header variants; the files git
writes are generated here, by the installed git, over the states the finding
measures."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from vsdd.hooks import gitfs

_HEADER = b"# pack-refs with: peeled fully-peeled sorted \n"

#: The header variants of a ``packed-refs``: the words reordered, the
#: trailing space lost, the space doubled, the peel clause alone, a foreign
#: header, and no header at all — every one a mutation of the written form,
#: none of it a form the writer gives.
_HEADER_VARIANTS = (
    b"# pack-refs with: peeled fully-peeled sorted\n",
    b"# pack-refs with: peeled fully-peeled \n",
    b"# pack-refs with: peeled \n",
    b"# pack-refs with: peeled fully-peeled sorted  \n",
    b"# pack-refs with: sorted peeled fully-peeled \n",
    b"# packed-refs\n",
    b"",
)

#: Prefix variants of a symref, a pointer and a commondir: spacings and
#: terminators git does not write.
_PREFIX_VARIANTS: dict[bytes, tuple[bytes, ...]] = {
    b"ref: refs/heads/topic\n": (
        b"ref:refs/heads/topic\n",
        b"ref:  refs/heads/topic\n",
        b"ref:\trefs/heads/topic\n",
        b"ref: refs/heads/topic",
        b"ref: refs/heads/topic\n\n",
        b"ref: refs/heads/topic\r\n",
    ),
}

# --- the grammars: one regular definition per written form, independent of
# --- the readers' code. Each is equivalent to its reader over the universe
# --- the mutations below draw from, and the property holds the two together.


_HEAD_SYMREF = re.compile(
    rb"ref: refs/heads/[A-Za-z0-9.\-]+(?:/[A-Za-z0-9.\-]+)*\n"
)
_HEAD_DETACHED = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})\n")
_POINTER = re.compile(rb"gitdir: [^\n\r\x00]+\n")
#: One line of ``../..`` or of an absolute path, and one newline: a body
#: carrying a NUL or a newline is no form git writes, and one ending in a
#: carriage return neither — the reader trims one trailing newline and then
#: one trailing carriage return, git's own reading, so a body that still
#: ends in the carriage return is written back without it and the bytes
#: differ. A carriage return inside the path is the path's own byte.
_COMMONDIR_ABSOLUTE = re.compile(rb"/[^\n\x00]+\n")
_COMMONDIR_CLIMB = re.compile(rb"\.\./\.\.\n")


def _commondir_matches(data: bytes) -> bool:
    if data.endswith(b"\r\n"):
        return False
    return bool(_COMMONDIR_ABSOLUTE.fullmatch(data)
                or _COMMONDIR_CLIMB.fullmatch(data))

_PACKED_ID = rb"(?:[0-9a-f]{40}|[0-9a-f]{64})"
#: One record line and one peel line, as the split holds them — the newline
#: is gone with the split, the names one component-climb of the plain name
#: bytes.
_PACKED_RECORD = re.compile(_PACKED_ID + rb" [A-Za-z0-9.\-]+(?:/[A-Za-z0-9.\-]+)*")
_PACKED_PEEL = re.compile(rb"\^" + _PACKED_ID)


def _packed_matches(data: bytes) -> bool:
    """The written form of a ``packed-refs``, as the grammars above define
    it: the header exactly git's own, then records of one id width through
    the file — one object format per repository — of strictly ascending
    refnames, each optionally peeled by a ``^<id>`` line directly behind it,
    of the file's width, and the whole terminated by the newline. The
    ordering, the width and the peel's placement are the form's own: git's
    ``pack-refs`` writes no other file, and the reader may not answer one."""
    lines = data.split(b"\n")
    if not data.endswith(b"\n") or lines[-1] != b"":
        return False
    lines = lines[:-1]
    if not lines or lines[0] != _HEADER[:-1]:
        return False
    width = 0
    last = None
    after_record = False
    for line in lines[1:]:
        if line.startswith(b"^"):
            if not after_record or not _PACKED_PEEL.fullmatch(line):
                return False
            if len(line) - 1 != width:
                return False
            after_record = False
            continue
        if not _PACKED_RECORD.fullmatch(line):
            return False
        oid, name = line.split(b" ", 1)
        if width and len(oid) != width:
            return False
        width = len(oid)
        if last is not None and not name > last:
            return False
        last = name
        after_record = True
    return True


def _git(*argv, cwd):
    done = subprocess.run(["git", *argv], cwd=str(cwd),
                          capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, (argv, done.stderr)
    return done.stdout.strip()


def _commit(repo, message: str) -> None:
    (repo / "f.txt").write_text("x\n")
    _git("add", ".", cwd=repo)
    _git("-c", "user.email=t@t", "-c", "user.name=T",
         "commit", "-qm", message, cwd=repo)


def _git_written_forms(tmp_path: Path) -> list[tuple[str, Path, bytes]]:
    """The four files as the installed git writes them, one ``(kind, path,
    bytes)`` row per state: a repository born on a branch, an unborn
    symbolic head, a first commit, a switch, a detached head, a linked
    worktree absolute and relative (``worktree.useRelativePaths``), a worktree
    moved and repaired, a ``packed-refs`` over branches and lightweight and
    annotated tags and a ``refs/original/refs/tags`` record of the tag, a
    clone, and a sha256 repository. Every row's file stands still once
    captured, so the answers asked of git afterwards are the row's own."""
    tmp_path.mkdir(exist_ok=True)
    rows: list[tuple[str, Path, bytes]] = []

    for name, switch, detach in (("born", False, False),
                                 ("committed", False, False),
                                 ("topical", True, False),
                                 ("detached", False, True)):
        place = tmp_path / name
        _git("init", "-q", "-b", "main", str(place), cwd=tmp_path)
        if name != "born":
            _commit(place, "one")
        if switch:
            _git("switch", "-qc", "topic", cwd=place)
        if detach:
            _git("checkout", "-q", "--detach", cwd=place)
        rows.append(("HEAD", place / ".git" / "HEAD",
                     (place / ".git" / "HEAD").read_bytes()))

    repo = tmp_path / "repo"
    _git("init", "-q", "-b", "main", str(repo), cwd=tmp_path)
    _commit(repo, "one")

    worktree = tmp_path / "wt-story"
    _git("worktree", "add", "-q", str(worktree), "-b", "story/S-9.01",
         cwd=repo)
    rows.append(("pointer", worktree / ".git", (worktree / ".git").read_bytes()))
    admin = Path(_git("rev-parse", "--git-dir", cwd=worktree))
    rows.append(("commondir", admin / "commondir",
                 (admin / "commondir").read_bytes()))

    _git("config", "worktree.useRelativePaths", "true", cwd=repo)
    relative = tmp_path / "wt-rel"
    _git("worktree", "add", "-q", str(relative), "-b", "wt-rel-branch",
         cwd=repo)
    moved = tmp_path / "wt-moved"
    shutil.move(str(relative), str(moved))
    _git("worktree", "repair", str(moved), cwd=repo)
    # the repaired pointer is the relative spelling, written at the add and
    # rewritten by the repair; the row is taken from the moved worktree, the
    # only place the pointer still lives at
    rows.append(("pointer", moved / ".git", (moved / ".git").read_bytes()))

    _git("tag", "light", cwd=repo)
    _git("tag", "-a", "heavy", "-m", "heavy", cwd=repo)
    heavy = _git("rev-parse", "heavy", cwd=repo)
    _git("update-ref", "refs/original/refs/tags/heavy", heavy, cwd=repo)
    _git("branch", "side", cwd=repo)
    _git("pack-refs", "--all", cwd=repo)
    packed = (repo / ".git" / "packed-refs").read_bytes()
    rows.append(("packed-refs", repo / ".git" / "packed-refs", packed))

    clone = tmp_path / "cloned"
    _git("clone", "-q", str(repo), str(clone), cwd=tmp_path)
    rows.append(("packed-refs", clone / ".git" / "packed-refs",
                 (clone / ".git" / "packed-refs").read_bytes()))
    rows.append(("HEAD", clone / ".git" / "HEAD",
                 (clone / ".git" / "HEAD").read_bytes()))

    wide = tmp_path / "wide"
    _git("init", "-q", "-b", "main", "--object-format=sha256", str(wide),
         cwd=tmp_path)
    _commit(wide, "sha256")
    _git("checkout", "-q", "--detach", cwd=wide)
    rows.append(("HEAD", wide / ".git" / "HEAD",
                 (wide / ".git" / "HEAD").read_bytes()))
    _git("pack-refs", "--all", cwd=wide)
    rows.append(("packed-refs", wide / ".git" / "packed-refs",
                 (wide / ".git" / "packed-refs").read_bytes()))
    return rows


def _git_answers(kind: str, path: Path, data: bytes):
    """Git's own answer for one row of the corpus, asked at the place the
    row's file belongs to: the branch or id a ``HEAD`` carries, the git
    directory and common directory a pointer and a ``commondir`` name, the
    id of every record a ``packed-refs`` holds."""
    if kind == "HEAD":
        place = path.parents[1]
        symbolic = subprocess.run(
            ["git", "-C", str(place), "symbolic-ref", "-q", "--short", "HEAD"],
            capture_output=True, text=True, timeout=120,
        )
        revparse = subprocess.run(
            ["git", "-C", str(place), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=120,
        )
        name = symbolic.stdout.strip() if symbolic.returncode == 0 else None
        sha = revparse.stdout.strip() if revparse.returncode == 0 else None
        return name, sha
    if kind == "pointer":
        done = subprocess.run(
            ["git", "-C", str(path.parent), "rev-parse", "--git-dir"],
            capture_output=True, text=True, timeout=120,
        )
        assert done.returncode == 0, (path, done.stderr)
        return Path(done.stdout.strip())
    if kind == "commondir":
        done = subprocess.run(
            ["git", "-C", str(path.parents[1]), "rev-parse",
             "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, timeout=120,
        )
        assert done.returncode == 0, (path, done.stderr)
        return Path(done.stdout.strip())
    raise AssertionError(kind)


def test_git_wrote_forms_are_read(tmp_path):
    """Every file the installed git writes over the states of the ruling is
    read, and the reader answers git's own answer for it: the branch a
    ``HEAD`` of the written form carries is the branch ``git symbolic-ref``
    names, the commit ``head_sha`` answers is ``git rev-parse``'s, the
    pointer's target is the administrative directory ``git rev-parse
    --git-dir`` names of the worktree, the ``commondir`` is the common
    directory git resolves — the moved-and-repaired worktree among the rows
    — and the ``packed-refs`` holds every id git resolves (the finding
    fix-git-forms-C2-1; the ``refs/original`` peel of fix-git-forms-C2-2
    among them)."""
    repo = tmp_path / "repo"
    _git("init", "-q", "-b", "main", str(repo), cwd=tmp_path)
    _commit(repo, "one")
    sha = _git("rev-parse", "HEAD", cwd=repo)
    assert gitfs.head_name(repo / ".git") == ("branch", "main")
    assert gitfs.head_sha(repo) == sha

    worktree = tmp_path / "wt"
    _git("worktree", "add", "-q", str(worktree), "-b", "story/S-9.01",
         cwd=repo)
    admin = Path(_git("rev-parse", "--git-dir", cwd=worktree))
    pointer = worktree / ".git"
    assert gitfs._gitfile_target(pointer.read_bytes()) == \
        os.fsencode(str(admin))
    assert gitfs.git_dir(worktree) == admin
    assert gitfs._read_common_dir(admin) == (True, "../..")
    assert gitfs.branch(worktree) == "story/S-9.01"
    assert gitfs.head_sha(worktree) == sha

    _git("tag", "light", cwd=repo)
    _git("tag", "-a", "heavy", "-m", "heavy", cwd=repo)
    heavy = _git("rev-parse", "heavy", cwd=repo)
    _git("update-ref", "refs/original/refs/tags/heavy", heavy, cwd=repo)
    _git("branch", "side", cwd=repo)
    _git("pack-refs", "--all", cwd=repo)
    packed = (repo / ".git" / "packed-refs").read_bytes()
    assert gitfs.head_sha(repo) == _git("rev-parse", "HEAD", cwd=repo)
    assert gitfs._packed_id(repo / ".git", b"refs/heads/main") == sha
    assert gitfs._packed_id(repo / ".git", b"refs/tags/heavy") == heavy
    assert gitfs._packed_id(
        repo / ".git", b"refs/original/refs/tags/heavy") == heavy
    original = heavy.encode() + b" refs/original/refs/tags/heavy\n"
    at = packed.find(original)
    assert at >= 0, packed  # git peels the refs/original record too
    assert packed[at + len(original):].startswith(b"^" + sha.encode()), packed

    clone = tmp_path / "cloned"
    _git("clone", "-q", str(repo), str(clone), cwd=tmp_path)
    assert gitfs._packed_id(
        clone / ".git", b"refs/remotes/origin/main") == sha

    _git("symbolic-ref", "HEAD", "refs/heads/unborn", cwd=repo)
    assert gitfs.head_name(repo / ".git") == ("branch", "unborn")

    wide = tmp_path / "wide"
    _git("init", "-q", "-b", "main", "--object-format=sha256", str(wide),
         cwd=tmp_path)
    _commit(wide, "sha256")
    wide_sha = _git("rev-parse", "HEAD", cwd=wide)
    assert len(wide_sha) == 64
    _git("checkout", "-q", "--detach", cwd=wide)
    assert gitfs.head_sha(wide) == wide_sha
    assert gitfs.head_name(wide / ".git") == ("detached", wide_sha)
    _git("pack-refs", "--all", cwd=wide)
    _git("checkout", "-q", "-b", "again", cwd=wide)
    _git("pack-refs", "--all", cwd=wide)
    assert gitfs.head_sha(wide) == _git("rev-parse", "HEAD", cwd=wide)

    # the whole corpus, every row answered with git's own answer
    for kind, path, data in _git_written_forms(tmp_path / "corpus"):
        if kind == "HEAD":
            name, sha1 = _git_answers(kind, path, data)
            reading = gitfs._head_name_and_loose_id(path.parent)
            assert reading is not None, (path, data)
            if name is None:
                assert reading[0] == "detached" and reading[1] == sha1, (path,)
            else:
                assert reading[0] == "branch" and reading[1] == name, (path,)
            directory = path.parents[1]
            if sha1 is not None:
                assert gitfs.head_sha(directory) == sha1, (path, data)
        elif kind == "pointer":
            wanted = _git_answers(kind, path, data)
            answered = gitfs.git_dir(path.parent)
            assert answered is not None, (path, data)
            assert os.path.realpath(answered) == os.path.realpath(wanted), \
                (path, data)
        elif kind == "commondir":
            wanted = _git_answers(kind, path, data)
            store = gitfs._ref_store(path.parent)
            assert store is not None, (path, data)
            assert os.path.realpath(store) == os.path.realpath(wanted), \
                (path, data)
        elif kind == "packed-refs":
            place = path.parents[1]
            for line in data.split(b"\n"):
                if not line or line.startswith((b"#", b"^")):
                    continue
                oid, name = line.split(b" ", 1)
                asked = subprocess.run(
                    ["git", "-C", str(place), "rev-parse", name.decode()],
                    capture_output=True, text=True, timeout=120,
                )
                assert asked.returncode == 0, (name, asked.stderr)
                assert asked.stdout.strip() == oid.decode(), (name, data)
                assert gitfs._packed_id(path.parent, name) == oid.decode(), \
                    (name, data)


def _mutants(data: bytes):
    """Every single-byte mutation of ``data`` — an inserted, replaced or
    deleted byte of newline, carriage return, tab, space and vertical tab,
    a NUL and the non-hex letter ``g`` (so an id carries a byte no id of
    git's carries), a case-flipped letter — every line doubled, the file's
    header variants, and each record id and each peel id of a packed form
    replaced by a lower-case id of the other width, 40 to 64 and 64 to 40
    (the finding fix-git-forms-C2-1). Deterministic: the draw is the whole
    set."""
    seen: set[bytes] = set()
    letters = frozenset(b"abcdefghijklmnopqrstuvwxyz"
                        b"ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    for at in range(len(data)):
        for tail in (b"\n", b"\r", b"\t", b" ", b"\x0b"):
            seen.add(data[:at] + tail + data[at:])
            seen.add(data[:at] + tail + data[at + 1:])
        seen.add(data[:at] + data[at + 1:])
        for replace in (b"\x00", b"g"):
            seen.add(data[:at] + replace + data[at + 1:])
        if data[at:at + 1] in letters:
            flipped = bytes([data[at] ^ 0x20])
            seen.add(data[:at] + flipped + data[at + 1:])
    parts = data.split(b"\n")
    for index in range(len(parts) - 1):
        copy = list(parts)
        copy.insert(index, parts[index])
        seen.add(b"\n".join(copy))
    for variant in _HEADER_VARIANTS:
        if data.startswith(b"#"):
            body = data[len(_HEADER):] if data.startswith(_HEADER) else b""
            seen.add(variant + body)
    for stem, variants in _PREFIX_VARIANTS.items():
        if data == stem:
            seen.update(variants)
    # one width of id per file is the form's own: a record id or a peel id
    # of the other width mixed in is a mutant the grammar refuses
    width_run = re.compile(
        rb"(?:(?<=\n)|(?<=\^))([0-9a-f]{40}|[0-9a-f]{64})(?=[ \n])")
    for match in width_run.finditer(b"\n" + data):
        at = match.start(1) - 1
        body = match.group(1)
        other = (body + b"0" * 24)[:64] if len(body) == 40 else body[:40]
        seen.add(data[:at] + other + data[at + len(body):])
    seen.discard(data)
    seen.discard(b"")
    return sorted(seen)


def test_head_forms_round_trip(tmp_path):
    """The ``HEAD`` reader's rule is the round trip itself: over every
    mutation of the forms git writes, the reader answers exactly when the
    mutant stands in the written form the grammars define — one ``ref:
    refs/heads/<name>`` and one newline, or one id of 40 or 64 and one
    newline — and its answer written back equals the bytes it read (the
    ruling on the finding fix-git-forms-C2-1). Breaks: the comparison
    replaced by a prefix test, under which a detached ``HEAD`` with bytes
    behind the id answers; the tail's strictness dropped."""
    forms = [
        b"ref: refs/heads/main\n",
        b"ref: refs/heads/story/S-9.01\n",
        b"ref: refs/heads/wt-rel-branch\n",
        b"a" * 40 + b"\n",
        b"b" * 64 + b"\n",
    ]
    directory = tmp_path / "head"
    directory.mkdir()
    for data in forms:
        for mutant in _mutants(data):
            (directory / "HEAD").write_bytes(mutant)
            reading = gitfs._head_name_and_loose_id(directory)
            matched = bool(_HEAD_SYMREF.fullmatch(mutant)
                           or _HEAD_DETACHED.fullmatch(mutant))
            assert (reading is not None) == matched, (mutant, reading)
            if reading is None:
                continue
            kind, value = reading[0], reading[1]
            if kind == "branch":
                written = gitfs._write_head_symref(
                    b"refs/heads/" + value.encode(
                        "utf-8", errors="surrogateescape"))
            else:
                written = gitfs._write_head_oid(value.encode("ascii"))
            assert written is not None and written == mutant, (
                mutant, reading)


def test_pointer_forms_round_trip(tmp_path):
    """The pointer reader's rule is the round trip itself: over every
    mutation of the forms git writes, the reader answers exactly when the
    mutant stands in the written form the grammar defines — ``gitdir: ``
    then a path of no newline, carriage return or NUL, then one newline —
    and its answer written back equals the bytes it read (the ruling on the
    finding fix-git-forms-C2-1). Breaks: the comparison replaced by a prefix
    test, under which a pointer without its newline answers; the NUL
    refusal dropped from the writer, under which a NUL path answers."""
    forms = [
        b"gitdir: /place/repo/.git/worktrees/wt-story\n",
        b"gitdir: ../repo/.git/worktrees/wt-rel\n",
        b"gitdir: /place/repo/.git\n",
    ]
    for form in forms:
        for mutant in _mutants(form):
            answer = gitfs._gitfile_target(mutant)
            matched = bool(_POINTER.fullmatch(mutant))
            assert (answer is not None) == matched, (mutant, answer)
            if answer is None:
                continue
            written = gitfs._write_gitfile(answer)
            assert written is not None and written == mutant, (mutant, answer)
    for mutant in (b"gitdir: /place/repo/.git", b"gitdir:/place\n",
                   b"gitdir:  /place\n", b"gitdir: /place\n\n",
                   b"gitdir: /place\r\n"):
        answer = gitfs._gitfile_target(mutant)
        if answer is not None:
            written = gitfs._write_gitfile(answer)
            assert written is not None and written == mutant, (mutant, answer)


def test_commondir_forms_round_trip(tmp_path):
    """The ``commondir`` reader's rule is the round trip itself: over every
    mutation of the forms git writes, the reader answers exactly when the
    mutant stands in the written form the grammar defines — one line of
    ``../..`` or of an absolute path, and one newline — and its answer
    written back equals the bytes it read (the ruling on the finding
    fix-git-forms-C2-1). Break: the comparison replaced by a prefix test,
    under which a ``commondir`` without its newline answers."""
    forms = [
        b"../..\n",
        b"/place/repo/.git\n",
    ]
    place = tmp_path / "place"
    place.mkdir()
    for form in forms:
        for mutant in _mutants(form):
            (place / "commondir").write_bytes(mutant)
            ok, text = gitfs._read_common_dir(place)
            matched = _commondir_matches(mutant)
            assert (ok and text is not None) == matched, (mutant, ok, text)
            if not ok or text is None:
                continue
            written = gitfs._write_common_dir(os.fsencode(text))
            assert written is not None and written == mutant, (mutant, text)
    for mutant in (b"../..", b"/place/repo/.git", b"../..\r\n",
                   b" ../..\n", b"../..\n\n", b"../../..\n"):
        (place / "commondir").write_bytes(mutant)
        ok, text = gitfs._read_common_dir(place)
        matched = _commondir_matches(mutant)
        assert (ok and text is not None) == matched, (mutant, ok, text)
        if ok and text is not None:
            written = gitfs._write_common_dir(os.fsencode(text))
            assert written is not None and written == mutant, (mutant, text)


def test_packed_refs_forms_round_trip():
    """The ``packed-refs`` reader's rule is the round trip itself: over every
    mutation of the forms git writes, the reader answers exactly when the
    mutant stands in the written form the grammar defines — git's header,
    records of one width and strictly ascending names, each optionally
    peeled directly behind it, terminated — and its records written back
    equal the bytes it read (the ruling on the finding fix-git-forms-C2-1,
    one width per file and every id the writer's own check since the second
    round on it). Breaks: the comparison replaced by a prefix test, under
    which an unterminated last line answers; the ids' checks dropped from
    the writer, under which a record or a peel of no id answers."""
    sha = b"a" * 40
    wide = b"b" * 64
    forms = [
        _HEADER + sha + b" refs/heads/main\n",
        _HEADER + sha + b" refs/heads/main\n" + sha + b" refs/tags/light\n",
        _HEADER + sha + b" refs/heads/main\n" + b"b" * 40 +
        b" refs/tags/heavy\n^" + sha + b"\n",
        _HEADER + wide + b" refs/heads/main\n",
        _HEADER + wide + b" refs/heads/main\n^" + wide + b"\n",
        sha + b" refs/heads/topic\n",  # git writes no headerless file
    ]
    for form in forms:
        for mutant in _mutants(form):
            records = gitfs._packed_refs_form(mutant)
            matched = _packed_matches(mutant)
            assert (records is not None) == matched, (mutant, records)
            if records is None:
                continue
            written = gitfs._write_packed_refs(records)
            assert written is not None and written == mutant, (mutant, records)
    for mutant in (_HEADER + sha + b" refs/heads/main",
                   _HEADER + sha + b" refs/heads/mm\n^" + sha,
                   _HEADER + b"^" + sha + b"\n" + sha + b" refs/heads/zz\n",
                   _HEADER + sha + b" refs/heads/zz\n^" + sha + b"\n^"
                   + sha + b"\n",
                   _HEADER + sha + b" refs/heads/zz\r\n"):
        records = gitfs._packed_refs_form(mutant)
        if records is not None:
            written = gitfs._write_packed_refs(records)
            assert written is not None and written == mutant, (mutant, records)
